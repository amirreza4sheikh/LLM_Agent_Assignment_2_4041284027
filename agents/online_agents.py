from __future__ import annotations
import os
from autogen_ext.models.openai import OpenAIChatCompletionClient
from .author import build_author
from .editor import build_editor
from .storyteller import build_storyteller
def create_agents():
    api_key = os.getenv("AVALAI_API_KEY", "").strip()
    if not api_key or api_key.lower().startswith("put_your"):
        raise RuntimeError("AVALAI_API_KEY تنظیم نشده است. فایل .env را تکمیل کنید یا متغیر محیطی را تنظیم کنید.")
    model = os.getenv("AVALAI_MODEL", "gpt-4o-mini").strip()
    base_url = os.getenv("AVALAI_BASE_URL", "https://api.avalai.ir/v1").strip()
    client = OpenAIChatCompletionClient(model=model, api_key=api_key, base_url=base_url)
    agents = {"Author": build_author(client), "Editor": build_editor(client), "Storyteller": build_storyteller(client)}
    return client, agents
