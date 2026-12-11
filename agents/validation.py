from __future__ import annotations
import re
from typing import Any
REQUIRED_TOP = {"story_id", "child", "story_request"}
REQUIRED_CHILD = {"first_name", "age", "interests", "favorite_character", "reading_level"}
REQUIRED_REQUEST = {"theme", "moral", "setting", "target_word_count", "must_include", "avoid"}
SENSITIVE_KEYS = {"last_name", "surname", "address", "phone", "phone_number", "school", "school_name", "email", "national_id", "image", "photo", "birth_date"}
class InputValidationError(ValueError):
    pass
def validate_input(data: Any) -> dict:
    if not isinstance(data, dict):
        raise InputValidationError("ورودی باید یک شیء JSON باشد.")
    missing = REQUIRED_TOP - data.keys()
    if missing:
        raise InputValidationError(f"کلیدهای اصلیِ لازم وجود ندارند: {', '.join(sorted(missing))}")
    child, req = data.get("child"), data.get("story_request")
    if not isinstance(child, dict) or not isinstance(req, dict):
        raise InputValidationError("child و story_request باید شیء JSON باشند.")
    if SENSITIVE_KEYS.intersection(k.lower() for k in child):
        raise InputValidationError("برای حفظ حریم خصوصی کودک، اطلاعات هویتی حساس را وارد نکنید.")
    mc, mr = REQUIRED_CHILD - child.keys(), REQUIRED_REQUEST - req.keys()
    if mc or mr:
        raise InputValidationError(f"فیلدهای ناقص: child={sorted(mc)} ؛ story_request={sorted(mr)}")
    if not isinstance(child["first_name"], str) or not child["first_name"].strip() or len(child["first_name"]) > 40:
        raise InputValidationError("first_name باید یک نام کوتاه و غیرخالی باشد.")
    if not isinstance(child["age"], int) or not 3 <= child["age"] <= 12:
        raise InputValidationError("سن کودک باید عددی بین ۳ تا ۱۲ باشد.")
    if not isinstance(child["interests"], list) or not child["interests"]:
        raise InputValidationError("interests باید فهرستی غیرخالی باشد.")
    if not isinstance(req["must_include"], list) or not isinstance(req["avoid"], list):
        raise InputValidationError("must_include و avoid باید فهرست باشند.")
    if not isinstance(req["target_word_count"], int) or not 80 <= req["target_word_count"] <= 1200:
        raise InputValidationError("target_word_count باید عددی بین ۸۰ تا ۱۲۰۰ باشد.")
    for field in ("theme", "moral", "setting", "favorite_character", "reading_level"):
        value = req.get(field) if field in req else child.get(field)
        if not isinstance(value, str) or not value.strip():
            raise InputValidationError(f"فیلد {field} نباید خالی باشد.")
    return data
def word_count(text: str) -> int:
    return len(re.findall(r"\S+", text.strip()))
def age_range(age: int) -> str:
    if age <= 5:
        return "3-5"
    if age <= 8:
        return "6-8"
    if age <= 10:
        return "9-10"
    return "11-12"
def required_presence_score(story: str, must_include: list[str]) -> tuple[int, list[str]]:
    normalized = story.replace("ي", "ی").replace("ك", "ک").lower()
    missing = []
    for item in must_include:
        phrase = str(item).replace("ي", "ی").replace("ك", "ک").lower().strip()
        if phrase and phrase not in normalized:
            tokens = [t for t in re.findall(r"[\wآ-ی]+", phrase) if len(t) > 2]
            if not tokens or not any(t in normalized for t in tokens):
                missing.append(str(item))
    return len(must_include) - len(missing), missing
