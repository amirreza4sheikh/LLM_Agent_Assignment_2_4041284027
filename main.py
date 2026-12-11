from __future__ import annotations
import argparse, asyncio, json, os, sys
from pathlib import Path
try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*a, **k):
        return False
from agents.validation import validate_input, InputValidationError, word_count
from agents.workflow import RunLogger, run_online, make_output
from agents.offline_demo import make_demo_story, offline_review
ROOT = Path(__file__).resolve().parent
def parse_args():
    p = argparse.ArgumentParser(description="Three-agent children story system with AutoGen and AvalAI")
    p.add_argument("--input", required=True, help="input JSON path")
    p.add_argument("--output", required=True, help="output JSON path")
    p.add_argument("--mode", choices=["online", "offline-demo"], default="online")
    p.add_argument("--log", default=None)
    return p.parse_args()
async def async_main(args):
    load_dotenv(ROOT / ".env")
    input_path, output_path = Path(args.input), Path(args.output)
    if not input_path.is_absolute():
        input_path = Path.cwd() / input_path
    if not output_path.is_absolute():
        output_path = Path.cwd() / output_path
    data = json.loads(input_path.read_text(encoding="utf-8-sig"))
    validate_input(data)
    log_path = Path(args.log) if args.log else ROOT / "logs" / f"{data['story_id']}_{args.mode}.log"
    if not log_path.is_absolute():
        log_path = Path.cwd() / log_path
    logger = RunLogger(log_path)
    logger.write("System", f"mode={args.mode}; story_id={data['story_id']}; offline mode is never used as fallback.")
    if args.mode == "offline-demo":
        logger.write("Mode notice", "OFFLINE DEMO: deterministic template and checks only. Not a live LLM. Not AutoGen collaboration. Not evidence of online execution.")
        story = make_demo_story(data)
        review = offline_review(data, story)
        logger.write("Author offline template", story)
        logger.write("Editor offline heuristic", json.dumps(review, ensure_ascii=False, indent=2))
        logger.write("Storyteller offline", "Narration step preserves the demo story unchanged.")
        result = make_output(data, story)
    else:
        try:
            from agents.online_agents import create_agents
        except ImportError as exc:
            raise RuntimeError("AutoGen packages are not installed. Run python -m pip install -r requirements.txt first.") from exc
        client, agents = create_agents()
        try:
            result = await run_online(data, agents, logger)
        finally:
            await client.close()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.write("Output", f"saved={output_path}; words={word_count(result['story'])}; exact_keys={list(result.keys())}")
    print(f"Done. Mode: {args.mode}. Output: {output_path}. Log: {log_path}")
    if args.mode == "offline-demo":
        print("NOTICE: offline demo is not a real AutoGen AvalAI run.")
def main():
    args = parse_args()
    try:
        asyncio.run(async_main(args))
    except (InputValidationError, json.JSONDecodeError, OSError, RuntimeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0
if __name__ == "__main__":
    raise SystemExit(main())
