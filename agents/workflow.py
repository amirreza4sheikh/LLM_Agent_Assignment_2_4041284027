from __future__ import annotations
import json, re
from datetime import datetime
from pathlib import Path
from .validation import word_count, age_range
MAX_REVISIONS = 2
class RunLogger:
    def __init__(self, path: Path):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("", encoding="utf-8")
    def write(self, role: str, content: str):
        stamp = datetime.now().astimezone().isoformat(timespec="seconds")
        with self.path.open("a", encoding="utf-8") as f:
            f.write(f"\n{'='*72}\n[{stamp}] {role}\n{'='*72}\n{content}\n")
async def ask(agent, prompt: str) -> str:
    from autogen_agentchat.messages import TextMessage
    from autogen_core import CancellationToken
    result = await agent.on_messages([TextMessage(content=prompt, source="user")], CancellationToken())
    content = result.chat_message.content
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError(f"عامل {agent.name} خروجی متنی خالی برگرداند.")
    return content.strip()
def _strict_bool(value, field: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value == 1:
            return True
        if value == 0:
            return False
        raise ValueError(f"فیلد {field} باید منطقی باشد.")
    if isinstance(value, str):
        s = value.strip().lower()
        if s in ("true", "1", "yes", "y", "t"):
            return True
        if s in ("false", "0", "no", "n", "f"):
            return False
        raise ValueError(f"فیلد {field} مقدار منطقی معتبر ندارد.")
    raise ValueError(f"فیلد {field} باید منطقی باشد.")
def _strict_score(value) -> int:
    if isinstance(value, bool):
        raise ValueError("فیلد score باید عدد صحیح باشد.")
    if isinstance(value, int):
        s = value
    elif isinstance(value, float):
        if not value.is_integer():
            raise ValueError("فیلد score باید عدد صحیح باشد.")
        s = int(value)
    elif isinstance(value, str):
        t = value.strip()
        try:
            s = int(t)
        except Exception:
            raise ValueError("فیلد score باید عدد صحیح باشد.")
    else:
        raise ValueError("فیلد score باید عدد صحیح باشد.")
    if s < 0 or s > 100:
        raise ValueError("فیلد score باید بین صفر تا صد باشد.")
    return s
def _strict_feedback(value):
    if isinstance(value, str):
        v = value.strip()
        if not v:
            raise ValueError("فیلد feedback نباید خالی باشد.")
        return [value]
    if isinstance(value, list):
        if not value:
            raise ValueError("فیلد feedback نباید خالی باشد.")
        out = []
        for x in value:
            if not isinstance(x, str) or not x.strip():
                raise ValueError("فیلد feedback باید فهرستی از متن باشد.")
            out.append(x)
        return out
    raise ValueError("فیلد feedback باید فهرست باشد.")
def extract_json(text: str) -> dict:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
    try:
        obj = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, flags=re.S)
        if not match:
            raise ValueError("Editor خروجی JSON معتبر برنگرداند.")
        obj = json.loads(match.group(0))
    keys = {"approved", "score", "feedback", "safety_ok", "word_count_ok"}
    if not isinstance(obj, dict) or not keys.issubset(obj):
        raise ValueError("ساختار JSON ویراستار ناقص است.")
    return {"approved": _strict_bool(obj["approved"], "approved"), "score": _strict_score(obj["score"]), "feedback": _strict_feedback(obj["feedback"]), "safety_ok": _strict_bool(obj["safety_ok"], "safety_ok"), "word_count_ok": _strict_bool(obj["word_count_ok"], "word_count_ok")}
def context(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)
def length_bounds(target: int):
    low = int(target * 0.85)
    high = int(target * 1.15)
    return low, high
def has_latin(text: str) -> bool:
    return bool(re.search(r"[A-Za-z]", text))
def sanitize_story(text: str) -> str:
    t = re.sub(r"\*\*(.*?)\*\*", r"\1", text, flags=re.S)
    t = re.sub(r"__(.*?)__", r"\1", t, flags=re.S)
    t = re.sub(r"[`\x23>]", "", t)
    t = re.sub(r"[A-Za-z]+", "گفت", t)
    t = re.sub(r"گفت(?:\s*گفت)+", "گفت", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()
async def run_online(data: dict, agents: dict, logger: RunLogger) -> dict:
    ctx = context(data)
    target = int(data["story_request"]["target_word_count"])
    low, high = length_bounds(target)
    author_prompt = f"بر اساس مشخصات زیر داستان را بنویس. طول داستان باید حدود {target} کلمه باشد و حتما بین {low} تا {high} کلمه بماند. تعداد کلمات را خودت بشمار و در صورت نیاز کوتاه یا بلند کن. کل داستان را فقط به فارسی بنویس و هیچ واژه انگلیسی به کار نبر. عنوان را در سطر اول بنویس.\n" + ctx
    draft = await ask(agents["Author"], author_prompt)
    logger.write("Author — پیش‌نویس اولیه", draft)
    candidates = []
    review = None
    for revision in range(MAX_REVISIONS + 1):
        editor_prompt = f"این داستان را با معیارهای سیستمی و ورودی ارزیابی کن. هدف طول {target} کلمه با بازه مجاز {low} تا {high} است. اگر حروف لاتین یا واژه انگلیسی دیدی تایید نکن. فقط JSON مقرر را بده.\nورودی:\n{ctx}\n\nداستان:\n{draft}"
        review_raw = await ask(agents["Editor"], editor_prompt)
        logger.write(f"Editor — ارزیابی نسخه {revision + 1}", review_raw)
        review = extract_json(review_raw)
        actual = word_count(draft)
        real_ok = low <= actual <= high
        latin_bad = has_latin(draft)
        deterministic = f"کنترل قطعی طول: واقعی {actual} کلمه؛ هدف {target}؛ بازه {low} تا {high}؛ طول درست است = {real_ok}؛ بدون حروف لاتین = {not latin_bad}. قضاوت مدل: approved={review['approved']} safety_ok={review['safety_ok']} word_count_ok={review['word_count_ok']} score={review['score']}"
        logger.write("Coordinator — کنترل قطعی طول و زبان", deterministic)
        if not real_ok:
            review["word_count_ok"] = False
            review["approved"] = False
            msg = f"طول واقعی داستان {actual} کلمه است و باید بین {low} تا {high} کلمه باشد. داستان را کوتاه یا بلند کن تا در بازه بماند."
            if msg not in review["feedback"]:
                review["feedback"].append(msg)
        else:
            review["word_count_ok"] = True
        if latin_bad:
            review["approved"] = False
            msg2 = "متن شامل حروف یا واژه انگلیسی است. کل داستان را فقط فارسی بازنویسی کن و هیچ واژه انگلیسی باقی نگذار."
            if msg2 not in review["feedback"]:
                review["feedback"].append(msg2)
        candidates.append({"story": draft, "review": review, "revision": revision})
        if review["approved"] and review["safety_ok"] and review["word_count_ok"] and not latin_bad:
            break
        if revision == MAX_REVISIONS:
            logger.write("Coordinator", "سقف دو دور اصلاح تمام شد؛ بهترین نسخه بر اساس امتیاز ویراستار انتخاب می‌شود.")
            break
        feedback = "\n".join(f"- {x}" for x in review["feedback"])
        draft = await ask(agents["Author"], f"داستان را با حفظ شخصیت‌ها و موضوع بر اساس بازخوردهای زیر اصلاح کن. طول نهایی باید بین {low} تا {high} کلمه باشد و کل متن فقط فارسی باشد. خروجی فقط داستان کامل باشد.\nبازخورد ویراستار:\n{feedback}\n\nنسخه فعلی:\n{draft}\n\nورودی اصلی:\n{ctx}")
        logger.write(f"Author — اصلاح شماره {revision + 1}", draft)
    safe_candidates = [x for x in candidates if x["review"].get("safety_ok") is True]
    if not safe_candidates:
        raise RuntimeError("هیچ نسخه‌ای از نظر ایمنی توسط Editor تأیید نشد؛ خروجی داستان تولید نشد.")
    best = max(safe_candidates, key=lambda x: (x["review"]["score"], x["revision"]))
    selected = best["story"]
    logger.write("Coordinator — نسخه منتخب", f"نسخه {best['revision'] + 1} با امتیاز {best['review']['score']} انتخاب شد. تعداد کلمات نسخه منتخب {word_count(selected)} است.")
    narrated = await ask(agents["Storyteller"], f"نسخه تأییدشده زیر را فقط برای بلندخوانی روان‌تر کن. ترتیب رویدادها، شخصیت‌ها، پیام و پایان را تغییر نده. طول را حدود {target} کلمه نگه دار بین {low} تا {high}. کل متن فقط فارسی باشد و هیچ واژه انگلیسی اضافه نکنی. عنوان را در سطر اول نگه دار.\n" + selected)
    logger.write("Storyteller — روایت برای بلندخوانی", narrated)
    final_review_raw = await ask(agents["Editor"], f"بازبینی نهایی انجام بده: بررسی کن داستانگو هیچ رویداد، شخصیت، پیام یا پایانی را تغییر نداده و ایمنی و خواسته‌ها حفظ شده‌اند. هدف طول {target} با بازه {low} تا {high} است و هیچ حروف لاتین نباید باشد. فقط JSON مقرر را بده.\nورودی اصلی:\n{ctx}\n\nنسخه منتخب پیش از داستانگو:\n{selected}\n\nنسخه داستانگو:\n{narrated}")
    logger.write("Editor — بازبینی نهایی داستانگو", final_review_raw)
    final_review = extract_json(final_review_raw)
    actual_n = word_count(narrated)
    real_ok_n = low <= actual_n <= high
    latin_bad_n = has_latin(narrated)
    logger.write("Coordinator — کنترل قطعی نهایی", f"کنترل قطعی نهایی: واقعی {actual_n} کلمه؛ هدف {target}؛ بازه {low} تا {high}؛ طول درست است = {real_ok_n}؛ بدون حروف لاتین = {not latin_bad_n}. قضاوت مدل: approved={final_review['approved']} safety_ok={final_review['safety_ok']} word_count_ok={final_review['word_count_ok']}")
    if not real_ok_n:
        final_review["word_count_ok"] = False
        final_review["approved"] = False
    else:
        final_review["word_count_ok"] = True
    if latin_bad_n:
        final_review["approved"] = False
    use_story = narrated
    if not (final_review["approved"] and final_review["safety_ok"] and final_review["word_count_ok"]) or latin_bad_n or not real_ok_n:
        fix_prompt = f"متن زیر را بازنویسی کن تا طول آن بین {low} تا {high} کلمه باشد و کل متن فقط فارسی باشد. رویدادها، شخصیت‌ها، پیام و پایان را تغییر نده. فقط داستان کامل را بده.\nمتن:\n{narrated}\n\nورودی اصلی:\n{ctx}"
        repaired = await ask(agents["Storyteller"], fix_prompt)
        logger.write("Storyteller — اصلاح طول و زبان", repaired)
        actual_r = word_count(repaired)
        real_ok_r = low <= actual_r <= high
        latin_bad_r = has_latin(repaired)
        logger.write("Coordinator — کنترل ترمیم", f"پس از ترمیم: واقعی {actual_r} کلمه؛ بازه {low} تا {high}؛ طول درست است = {real_ok_r}؛ بدون حروف لاتین = {not latin_bad_r}")
        if not latin_bad_r and real_ok_r:
            second_raw = await ask(agents["Editor"], f"این نسخه ترمیم‌شده را بازبینی کن. هدف طول {target} با بازه {low} تا {high} و بدون حروف لاتین. فقط JSON مقرر را بده.\nورودی:\n{ctx}\n\nداستان:\n{repaired}")
            logger.write("Editor — بازبینی ترمیم", second_raw)
            second = extract_json(second_raw)
            if second["approved"] and second["safety_ok"]:
                use_story = repaired
            else:
                logger.write("Coordinator", "بازبینی ترمیم تایید نشد؛ برای حفظ محتوای تأییدشده نسخه منتخب قبل از داستانگو استفاده می‌شود.")
                use_story = selected
        else:
            logger.write("Coordinator", "ترمیم هم طول یا زبان را درست نکرد؛ نسخه منتخب قبل از داستانگو استفاده می‌شود.")
            use_story = selected
    cleaned = sanitize_story(use_story)
    if cleaned != use_story:
        logger.write("Coordinator — پاک‌سازی نگارشی", "حروف لاتین و نشانه‌های اضافی پاک‌سازی شد تا خروجی نهایی کاملا فارسی باشد.")
    return make_output(data, cleaned)
def make_output(data: dict, story: str) -> dict:
    clean = sanitize_story(story)
    stripped = clean.lstrip()
    if stripped.startswith("عنوان:"):
        clean = stripped.replace("عنوان:", "", 1).strip()
    first = next((line.strip() for line in clean.splitlines() if line.strip()), "داستان کودکانه")
    title = re.sub(r"[*\x23_`]", "", first).strip().strip('"')
    title = re.sub(r"^(عنوان\s*:\s*|Title\s*:\s*)", "", title).strip()
    title = title[:160] or "داستان کودکانه"
    return {"story_id": str(data["story_id"]), "title": title, "story": clean.strip(), "moral": data["story_request"]["moral"], "age_range": age_range(data["child"]["age"])}
