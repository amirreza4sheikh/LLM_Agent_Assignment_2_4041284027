from __future__ import annotations
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def load_prompt(name: str) -> str:
    path = ROOT / "prompts" / f"{name}_system.txt"
    return path.read_text(encoding="utf-8")
