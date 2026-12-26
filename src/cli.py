import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Dict

# Ensure the parent directory (project root) is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.core import evaluate, summarize  # noqa: E402


def _load_input(path: str) -> Any:
    if path == "-":
        data = json.load(sys.stdin)
    else:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    return data


def _process(data: Any) -> Any:
    if isinstance(data, list):
        evaluated = [evaluate(item) for item in data]
        summary = summarize(evaluated)
        return {"evaluated": evaluated, "summary": summary}
    elif isinstance(data, dict):
        return evaluate(data)
    else:
        raise ValueError("Input JSON must be an object or an array of objects.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Injected Prompt Overhead Meter – CLI"
    )
    parser.add_argument(
        "json_path",
        help="Path to JSON file containing a sample or '-' to read from stdin",
    )
    args = parser.parse_args()

    try:
        raw = _load_input(args.json_path)
        result = _process(raw)
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        # Determine exit code
        if isinstance(result, dict) and "exit_code" in result:
            code = int(result["exit_code"])
        elif isinstance(result, dict) and "evaluated" in result:
            # Use the highest exit code among evaluated samples
            code = max(int(item.get("exit_code", 0)) for item in result["evaluated"])
        else:
            code = 0
        sys.exit(code)
    except Exception as exc:
        sys.stderr.write(f"Error: {exc}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
