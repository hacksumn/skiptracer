"""Offline repository checks. Does not import plugins or make network requests."""
import ast
import re
import sys
import tokenize
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKIP = {".git", ".venv", "venv", "env", "__pycache__", "node_modules", ".idea"}
LINK = re.compile(r'\]\(([^\s)]+)\)|\bsrc=["\']([^"\']+)["\']')


def paths(pattern):
    for path in ROOT.rglob(pattern):
        if not SKIP.intersection(path.relative_to(ROOT).parts):
            yield path


def main():
    failures = []
    count = 0
    for path in paths("*.py"):
        count += 1
        try:
            with tokenize.open(path) as source:
                ast.parse(source.read(), filename=str(path))
        except (SyntaxError, UnicodeError, OSError) as exc:
            failures.append(f"{path.relative_to(ROOT)}: {exc}")
    links = 0
    for path in paths("*.md"):
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeError, OSError) as exc:
            failures.append(f"{path.relative_to(ROOT)}: unreadable documentation: {exc}")
            continue
        for match in LINK.finditer(content):
            target = match.group(1) or match.group(2)
            try:
                url = urlsplit(target)
            except ValueError:
                failures.append(f"{path.relative_to(ROOT)}: malformed URL")
                continue
            if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
                continue
            links += 1
            candidate = path.parent / unquote(url.path)
            if not candidate.exists():
                failures.append(f"{path.relative_to(ROOT)}: missing {target}")
    print(f"Checked {count} Python files and {links} relative documentation links.")
    for failure in failures:
        print(failure, file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
