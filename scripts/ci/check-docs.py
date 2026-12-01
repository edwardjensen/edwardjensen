#!/usr/bin/env python3
"""Check the repo's Markdown: every relative link resolves, and no open checkbox sits outside a template or procedure.

From github-baselines, copied verbatim into each repo's scripts/ci/ and run as a step of its ci job. Standard library only (Python 3.9+), no network, read-only. Run it from the repo root: python3 scripts/ci/check-docs.py

Rules (each failure prints file:line: rule: message):
  link      every relative link or image in a Markdown file resolves to an existing file or folder. The #anchor is stripped and not checked; http(s):, mailto: and any other scheme, and pure #anchor links, are skipped; so are links inside fenced code blocks and inline code. A link starting with / is read from the repo root, as GitHub does. A link that climbs out of the repo (a sibling checkout such as ../github-baselines/) can't be checked in CI and is skipped. Files under the top-level templates/ folder, and any file containing the marker <!-- checklist-template -->, are skipped for links: their placeholder links (../sessions/YYYY-MM-DD-topic.md) resolve only once a record is filled in.
  open-box  no "- [ ]" line outside a fenced code block: open work lives in GitHub Issues, and records only hold done, superseded or dropped items. Allowed in any file under a .github/, templates/ or runbooks/ folder (the PR template, record templates and procedure checklists stay as boxes), and in any file containing the marker <!-- checklist-template -->.
It reads the Markdown files Git would commit (git ls-files: tracked, plus untracked files that aren't ignored).

Usage: check-docs.py [repo root]
"""
import pathlib
import re
import subprocess
import sys
from urllib.parse import unquote

OPEN_BOX = re.compile(r"^\s*[-*+] \[ \]")
BOX_ALLOWED_FOLDERS = {".github", "templates", "runbooks"}
BOX_MARKER = "<!-- checklist-template -->"
LINK_SKIP = ("templates/",)
INLINE_LINK = re.compile(r"\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)")
REFERENCE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")


def markdown_files(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"couldn't list the repo's files with git ls-files ({error}); run this from inside a git work tree")
    names = out.stdout.decode("utf-8", "replace").split("\0")
    return sorted(n for n in names if n.lower().endswith(".md") and (root / n).is_file())


def prose_lines(text):
    """(line number, line) for lines outside fenced code blocks."""
    fence = None
    for number, line in enumerate(text.split("\n"), 1):
        match = FENCE.match(line)
        if match:
            marker = match.group(1)
            if fence is None:
                fence = marker
            elif marker[0] == fence[0] and len(marker) >= len(fence) and not line.strip()[len(marker):].strip():
                fence = None
            continue
        if fence is None:
            yield number, line


def check_link(root, source, target):
    """None if the link is fine or not checkable here, otherwise the problem."""
    target = target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    if not target or target.startswith("#") or SCHEME.match(target):
        return None
    path = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if not path:
        return None
    resolved = (root / path.lstrip("/")) if path.startswith("/") else (source.parent / path)
    resolved = resolved.resolve()
    try:
        resolved.relative_to(root)
    except ValueError:
        return None
    if not resolved.exists():
        return f"{target} doesn't resolve to a file or folder"
    return None


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    problems = []
    files = markdown_files(root)
    for name in files:
        source = root / name
        text = source.read_text(encoding="utf-8", errors="replace")
        folders = set(pathlib.PurePosixPath(name).parts[:-1])
        boxes_allowed = bool(folders & BOX_ALLOWED_FOLDERS) or BOX_MARKER in text
        check_links = not name.startswith(LINK_SKIP) and BOX_MARKER not in text
        for number, line in prose_lines(text):
            if not boxes_allowed and OPEN_BOX.match(line):
                problems.append(f"{name}:{number}: open-box: an open checkbox; open work goes in a GitHub issue, and a record marks each item done, superseded or dropped")
            if not check_links:
                continue
            prose = INLINE_CODE.sub("", line)
            targets = [m.group(1) for m in INLINE_LINK.finditer(prose)]
            reference = REFERENCE.match(prose)
            if reference:
                targets.append(reference.group(1))
            for target in targets:
                problem = check_link(root, source, target)
                if problem:
                    problems.append(f"{name}:{number}: link: {problem}")
    for problem in problems:
        print(problem)
    if problems:
        print(f"{len(problems)} problem(s) in {len(files)} Markdown file(s).")
        return 1
    print(f"OK: {len(files)} Markdown file(s), every relative link resolves and no open checkbox outside templates and procedures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
