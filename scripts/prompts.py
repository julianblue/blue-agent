# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema>=4.23,<5", "pyyaml>=6,<7"]
# ///
"""Check, score and look up the prompts in this repo.

uv run scripts/prompts.py check [--write]    validate; --write updates the README list
uv run scripts/prompts.py score <name> <goal> <trust> <quality> <cost>    add one run to the averages
uv run scripts/prompts.py runs <name>    show local omp sessions that used the prompt
"""

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
BLOCKED_FILE = ROOT / ".blocked-words"
SESSIONS = Path.home() / ".omp" / "agent" / "sessions"
SCORES = ("goal", "trust", "quality", "cost")
START, END = "<!-- prompts:start -->", "<!-- prompts:end -->"


def split(text: str) -> tuple[dict, str]:
    """The details and the prompt text of one file."""
    match = re.match(r"---\n(.*?\n)---\n(.*)", text, re.DOTALL)
    if not match:
        raise ValueError("needs a details block between two '---' lines at the top")
    details = yaml.safe_load(match[1])
    if not isinstance(details, dict):
        raise ValueError("the details block must be a list of 'field: value' lines")
    return details, match[2].strip()


def git(*args: str) -> str | None:
    result = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=False)
    return result.stdout if result.returncode == 0 else None


def check_prompt(path: Path, validator: Draft202012Validator, base: str | None) -> list[str]:
    try:
        details, body = split(path.read_text("utf-8"))
    except (ValueError, yaml.YAMLError) as error:
        return [str(error)]
    errors = [
        f"{'.'.join(map(str, e.absolute_path)) or 'details'}: {e.message}"
        for e in validator.iter_errors(details)
    ]
    if errors:
        return errors
    if details["name"] != path.stem:
        errors.append(f"name: must be '{path.stem}', like the file")
    if not body:
        errors.append("the prompt text is missing")
    used, declared = set(re.findall(r"{{(.*?)}}", body)), set(details.get("inputs", {}))
    errors += [f"{{{{{name}}}}} is used but not listed in inputs" for name in sorted(used - declared)]
    errors += [f"inputs.{name}: not used in the prompt text" for name in sorted(declared - used)]
    score = details.get("score")
    if details["status"] == "tested" and not score:
        errors.append("status: 'tested' needs a score")
    if score and score["version"] > details["version"]:
        errors.append("score.version: newer than the prompt version")
    old = git("show", f"{base}:{path.relative_to(ROOT).as_posix()}") if base else None
    if old:
        try:
            before, old_body = split(old)
        except (ValueError, yaml.YAMLError):
            return errors  # not in this format yet
        if old_body != body and details["version"] <= before.get("version", 0):
            errors.append("version: the prompt text changed, so raise it")
    return errors


def blocked_words() -> list[str]:
    text = os.environ.get("BLOCKED_WORDS") or (
        BLOCKED_FILE.read_text("utf-8") if BLOCKED_FILE.exists() else ""
    )
    return [word for line in text.splitlines() if (word := line.strip())]


def check_blocked(words: list[str]) -> list[str]:
    """Places with a blocked word. The word itself is not printed: CI logs are public."""
    pattern = re.compile(
        rf"(?<![a-z0-9])(?:{'|'.join(map(re.escape, words))})(?![a-z0-9])", re.IGNORECASE
    )
    found = []
    for name in (git("ls-files", "-co", "--exclude-standard", "-z") or "").split("\0"):
        path = ROOT / name
        if not name or not path.is_file():
            continue
        if pattern.search(name):
            found.append("a file name contains a blocked word")
        lines = path.read_text("utf-8", errors="ignore").splitlines()
        found += [f"{name}:{n}: blocked word" for n, line in enumerate(lines, 1) if pattern.search(line)]
    return found


def overall(details: dict) -> str:
    score = details.get("score")
    if not score:
        return "untested"
    points = f"{sum(score[k] for k in SCORES) / len(SCORES):.1f}"
    if score["version"] != details["version"]:
        return f"untested (v{score['version']}: {points})"
    return points


def table(prompts: list[dict]) -> str:
    rows = ["| Prompt | What it does | Status | Score | Runs |", "|---|---|---|---|---|"]
    for p in prompts:
        about = p["description"].replace("|", "\\|")
        runs = p.get("score", {}).get("runs", 0)
        rows.append(
            f"| [{p['name']}](prompts/{p['name']}.md) | {about} | {p['status']} | {overall(p)} | {runs} |"
        )
    return "\n".join(rows)


def check(args: argparse.Namespace) -> int:
    schema = json.loads((ROOT / "schema" / "prompt.schema.json").read_text("utf-8"))
    validator = Draft202012Validator(schema)
    files = sorted((ROOT / "prompts").glob("*"))
    errors = [f"{p.name}: prompts/ holds only .md files" for p in files if p.suffix != ".md"]
    files = [p for p in files if p.suffix == ".md"]
    if not files:
        errors.append("no prompts found in prompts/")
    for path in files:
        errors += [f"{path.name}: {e}" for e in check_prompt(path, validator, args.base)]
    words = blocked_words()
    if words:
        errors += check_blocked(words)
    elif args.require_blocked_words:
        errors.append("no blocked words: add one per line to .blocked-words (it is not committed)")
    else:
        print("note: no blocked words set, so that check was skipped")
    if not errors:
        text = README.read_text("utf-8")
        head, rest = text.split(START)
        rows = table([split(p.read_text("utf-8"))[0] for p in files])
        updated = f"{head}{START}\n{rows}\n{END}{rest.split(END)[1]}"
        if updated != text and args.write:
            README.write_text(updated, "utf-8")
            print("updated README.md")
        elif updated != text:
            errors.append("README.md is out of date: run 'uv run scripts/prompts.py check --write'")
    print("\n".join(errors) if errors else f"ok: {len(files)} prompt(s)")
    return 1 if errors else 0


def add_score(args: argparse.Namespace) -> int:
    if not all(1 <= p <= 10 for p in args.points):
        sys.exit("scores go from 1 to 10")
    path = ROOT / "prompts" / f"{args.name}.md"
    text = path.read_text("utf-8")
    details, _ = split(text)
    old = details.get("score") or {}
    runs = old["runs"] if old.get("version") == details["version"] else 0
    lines = [f"score:\n  version: {details['version']}\n  runs: {runs + 1}\n"]
    for key, points in zip(SCORES, args.points, strict=True):
        mean = (old[key] * runs + points) / (runs + 1) if runs else points
        lines.append(f"  {key}: {round(mean, 2):g}\n")
    block = "".join(lines)
    head, body = text.removeprefix("---\n").split("\n---\n", 1)
    head = re.sub(r"^score:\n(?:  .*\n?)+", "", f"{head}\n", flags=re.MULTILINE)
    head = re.sub(r"^status: draft$", "status: tested", head, flags=re.MULTILINE)
    before, lessons, after = head.partition("lessons:\n")
    path.write_text(f"---\n{before}{block}{lessons}{after}---\n{body}", "utf-8")
    print(block, end="")
    return 0


def runs(args: argparse.Namespace) -> int:
    """Match on the prompt's fixed sentences, because its placeholders are filled in."""
    _, body = split((ROOT / "prompts" / f"{args.name}.md").read_text("utf-8"))
    parts = re.split(r"(?<=[.:])\s+|\n+", body)
    sentences = [s.strip() for s in parts if "{{" not in s and len(s.strip()) >= 40]
    if not sentences:
        sys.exit("the prompt has no fixed sentence long enough to search for")
    seen = set()
    for path in sorted(SESSIONS.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime):
        header, start, end, cost, models, project = {}, None, None, 0.0, Counter(), ""
        with path.open(encoding="utf-8", errors="ignore") as lines:
            for line in lines:
                # Cheap test first: the files are large and few contain the prompt.
                if not header and '"type":"session"' in line[:400]:
                    header = json.loads(line)
                    project = header.get("cwd", "")
                elif start is None and '"role":"user"' in line:
                    message = json.loads(line).get("message", {})
                    content = message.get("content") or ""
                    if isinstance(content, list):
                        content = "\n".join(c.get("text", "") for c in content)
                    if sum(s in content for s in sentences) * 2 >= len(sentences):
                        start = message["timestamp"]
                elif start is not None and '"role":"assistant"' in line:
                    message = json.loads(line).get("message", {})
                    end = message.get("timestamp") or end
                    models[message.get("model")] += 1
                    cost += ((message.get("usage") or {}).get("cost") or {}).get("total", 0)
        if start is None or start in seen:  # a forked session repeats the same message
            continue
        seen.add(start)
        began = datetime.fromtimestamp(start / 1000)
        hours = (end - start) / 3_600_000 if end else 0
        print(f"{began:%Y-%m-%d %H:%M}  {hours:.1f} h to the last answer  ${cost:.2f} main agent")
        print(f"  model    {', '.join(str(m) for m, _ in models.most_common())}")
        print(f"  project  {project}\n  session  {path}")
    print(f"{len(seen)} run(s) found in local omp sessions")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("check")
    command.add_argument("--write", action="store_true", help="update the list in README.md")
    command.add_argument("--base", help="commit to compare versions with")
    command.add_argument("--require-blocked-words", action="store_true")
    command.set_defaults(run=check)
    command = commands.add_parser("score")
    command.add_argument("name")
    command.add_argument("points", type=float, nargs=4, metavar="N", help="goal trust quality cost")
    command.set_defaults(run=add_score)
    command = commands.add_parser("runs")
    command.add_argument("name")
    command.set_defaults(run=runs)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
