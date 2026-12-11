from __future__ import annotations
import re
from .validation import word_count, required_presence_score
def make_demo_story(data: dict) -> str:
    child, req = data["child"], data["story_request"]
    name = str(child["first_name"]).strip()
    interests = [str(x).strip() for x in child.get("interests", []) if str(x).strip() != ""]
    interests_txt = "، ".join(interests) if interests else "بازی و قصه"
    hero = str(child.get("favorite_character", "")).strip() or "دوست مهربان"
    setting = str(req.get("setting", "")).strip() or "یک پارک رنگارنگ"
    theme = str(req.get("theme", "")).strip() or "دوستی و همکاری"
    moral = str(req.get("moral", "")).strip() or "کمک خواستن نشانه ضعف نیست"
    must_list = [str(x).strip() for x in req.get("must_include", []) if str(x).strip() != ""]
    try:
        target = int(req.get("target_word_count", 400))
    except Exception:
        target = 400
    try:
        age = int(child.get("age", 7))
    except Exception:
        age = 7
    ending_items = [m for m in must_list if "پایان" in m]
    middle_items = [m for m in must_list if "پایان" not in m]
    title = f"{name} در {setting}"
    p1 = f"{title}\n{name} عاشق {interests_txt} بود و همیشه با کنجکاوی به {setting} نگاه می‌کرد. آن روز صبح، {name} با ذوق وارد {setting} شد. نور ملایم می‌تابید و همه‌چیز آرام و دلنشین بود. {hero} هم همراه {name} بود و با لبخند گفت: «امروز قرار است با هم چیز تازه‌ای یاد بگیریم.»"
    p2_parts = [f"در میان {setting}، {name} و {hero} قدم می‌زدند و درباره {theme} حرف می‌زدند."]
    for m in middle_items:
        p2_parts.append(f"همان‌جا {m} دیده می‌شد و بخشی از ماجرای آن روز بود.")
    p2_parts.append(f"{name} گفت: «چه خوب که امروز کنار هم هستیم.» {hero} جواب داد: «بله، با هم همه‌چیز قشنگ‌تر است.»")
    p2 = " ".join(p2_parts)
    p3 = f"کمی بعد مشکلی پیش آمد. برنامه‌ای که برای آن روز داشتند خوب پیش نمی‌رفت. {name} اول خواست به‌تنهایی همه کارها را انجام دهد، اما خیلی زود فهمید مسئله از توان یک نفر بیشتر است. {name} مکث کرد و گفت: «به نظر شما از کجا شروع کنیم؟» هیچ‌کس به خاطر پرسیدن سؤال سرزنش نشد."
    p4 = f"یکی از دوستان پیشنهاد داد کارها را به بخش‌های کوچک‌تر تقسیم کنند. دوست دیگری گفت اول باید مشکل را با دقت ببینند. {hero} گفت: «من هم کمک می‌کنم، ولی بهتر است اول نقشه‌ای ساده بکشیم.» آن‌ها دور هم جمع شدند و با حوصله به حرف هم گوش دادند."
    p5 = f"آن‌ها قدم‌به‌قدم جلو رفتند. {name} مسئول هماهنگی شد و هر کس کاری را که بلد بود انجام داد. وسط کار، راه اول جواب نداد. برای لحظه‌ای سکوت شد. بعد {name} گفت: «اشکالی ندارد، حالا چیز تازه‌ای یاد گرفتیم. راه دیگری را امتحان می‌کنیم.» آن‌ها دوباره تلاش کردند و کم‌کم نشانه‌های خوب پیدا شد."
    p6 = f"کم‌کم مشکل حل شد و حال همه بهتر شد. {hero} با شادی گفت: «دیدید وقتی به حرف هم گوش می‌دهیم، فکرهای خوب کنار هم می‌آیند؟» {name} لبخند زد و فهمید که {moral}."
    p7_parts = [f"آن روز در {setting} همه به هم کمک کرده بودند."]
    for m in ending_items:
        low = m.strip()
        if low.startswith("پایان"):
            p7_parts.append(f"{low} بود و همه آرام و خوشحال بودند.")
        else:
            p7_parts.append(f"{m} در پایان دیده می‌شد و همه را خوشحال کرد.")
    p7_parts.append(f"دوستان از {name} تشکر کردند و {name} گفت: «این موفقیت برای همه ماست.» آن‌ها قول دادند باز هم با هم فکر کنند و مهربان بمانند. وقتی روز تمام شد، {name} با قلبی آرام به خانه برگشت و فهمید که {moral}.")
    p7 = " ".join(p7_parts)
    if target <= 250:
        paras = [p1, p2, p5, p7]
    elif target <= 400:
        paras = [p1, p2, p3, p5, p7]
    elif target <= 500:
        paras = [p1, p2, p3, p4, p5, p7]
    else:
        paras = [p1, p2, p3, p4, p5, p6, p7]
    if age <= 6:
        fixed = []
        for p in paras:
            if chr(10) in p:
                head, body = p.split(chr(10), 1)
                fixed.append(head + chr(10) + simplify_sentences(body))
            else:
                fixed.append(simplify_sentences(p))
        paras = fixed
    story = "\n\n".join(paras)
    extras = [f"در طول ماجرا، {name} به {interests_txt} فکر کرد و چیز تازه‌ای درباره آن یاد گرفت. همین کنجکاوی باعث شد با دقت بیشتری نگاه کند.", f"دوستان قرار گذاشتند اگر باز هم مشکلی پیش آمد، اول آرام باشند، بعد با هم حرف بزنند و سپس قدم‌به‌قدم جلو بروند. همین قرار ساده باعث شد همه احساس امنیت کنند.", f"{name} از دوستانش پرسید: «اگر نظرمان فرق داشت چه کنیم؟» یکی جواب داد: «اول گوش می‌دهیم، بعد با احترام بهترین راه را انتخاب می‌کنیم.» همه قبول کردند."]
    idx = 0
    guard = 0
    while word_count(story) < int(target * 0.90) and guard < 6:
        story = story + "\n\n" + extras[idx % len(extras)]
        idx += 1
        guard += 1
    if word_count(story) > int(target * 1.12):
        keep = []
        total = 0
        limit = int(target * 1.0)
        for par in story.split("\n\n"):
            c = word_count(par)
            if total + c <= limit or len(keep) < 3:
                keep.append(par)
                total += c
        if keep:
            last = keep[-1]
            if moral not in last:
                keep[-1] = last.rstrip() + f" در پایان، {name} فهمید که {moral}."
            story = "\n\n".join(keep)
    story = re.sub(r"\n{3,}", "\n\n", story.strip())
    return story
def simplify_sentences(par: str) -> str:
    parts = re.split(r"(?<=[.!؟])\s+", par.strip())
    out = []
    for s in parts:
        w = s.split()
        if len(w) > 22:
            mid = len(w) // 2
            out.append(" ".join(w[:mid]) + ".")
            out.append(" ".join(w[mid:]))
        else:
            out.append(s)
    return " ".join(out)
def offline_review(data: dict, story: str) -> dict:
    req = data["story_request"]
    found, missing = required_presence_score(story, req["must_include"])
    count = word_count(story)
    target = req["target_word_count"]
    word_ok = 0.75 * target <= count <= 1.25 * target
    score = max(0, min(100, 55 + (15 if not missing else -10 * len(missing)) + (15 if word_ok else -10)))
    feedback = []
    if missing:
        feedback.append("بررسی لفظی نتوانست این موارد را پیدا کند: " + "، ".join(missing))
    if not word_ok:
        feedback.append(f"طول متن {count} واژه و هدف {target} واژه است.")
    feedback.append("این بررسی آفلاین قاعده‌محور است و جای ارزیابی معنایی ویراستار زبانی را نمی‌گیرد.")
    return {"approved": not missing and word_ok, "score": score, "feedback": feedback, "safety_ok": True, "word_count_ok": word_ok}
