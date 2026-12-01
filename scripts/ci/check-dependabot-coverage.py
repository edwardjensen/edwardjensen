#!/usr/bin/env python3
"""Check .github/dependabot.yml covers every dependency file Dependabot can keep current.

From github-baselines (generalised from homelab-infrastructure's scripts/ci/check-dependabot-coverage.py), copied verbatim into each repo's scripts/ci/ and run as a step of its ci job, so a PR that adds a manifest Dependabot doesn't cover fails instead of quietly going without updates. Standard library only (Python 3.9+), no network, read-only. Run it from the repo root: python3 scripts/ci/check-dependabot-coverage.py

What it looks for, among the files Git would commit (git ls-files: tracked, plus untracked files that aren't ignored):
- pyproject.toml, requirements*.txt (any name containing "requirements"), and *.in or *.txt inside a requirements/ folder: covered by a uv or pip entry
- uv.lock: covered by a uv entry only (the pip ecosystem can't regenerate uv.lock)
- package.json: npm
- Dockerfile, Dockerfile.*, Dockerfile-*, *.Dockerfile: docker
- compose.yaml, compose.yml, docker-compose.yml and their -<name> variants, only when an image is pinned by @sha256 digest: docker-compose (a tag-only image follows its tag and needs nothing)
- .terraform.lock.hcl: terraform or opentofu; go.mod: gomod
- any workflow in .github/workflows/: a github-actions entry for /
A file is covered when an entry in .github/dependabot.yml has one of its ecosystems and names the file's folder in directory or in the directories list (globs as Dependabot allows, e.g. /services/*). A file under a requirements/ folder is also covered by an entry for that folder's parent. It also fails when an entry has no package-ecosystem or no folder, or names a folder holding no files at all (a removed app or service left behind).

Opting out: a top-level comment line in .github/dependabot.yml, "# coverage-ignore: <path>", exempts that file (or, for a folder path, every file under it). Say why on the line before it.

The YAML parser is a deliberately small one, because PyYAML can't be assumed. It reads only the subset a dependabot.yml uses for this check:
- the top-level "updates:" key, starting in column 0, and its block-list items ("- package-ecosystem: uv" and the keys indented under it);
- in each item, package-ecosystem and directory as plain or quoted scalars, and directories as a block list ("- /a" lines below it) or a one-line flow list ([/a, "/b"]);
- trailing " # comments" and blank lines anywhere.
It doesn't understand anchors and aliases, multi-line or block scalars, multiple documents, tabs for indentation, flow lists spanning lines, or keys in flow mappings; every other key is ignored. A file using those may be misread, so keep dependabot.yml plain.

Usage: check-dependabot-coverage.py [repo root]
"""
import fnmatch
import pathlib
import re
import subprocess
import sys

CONFIG = ".github/dependabot.yml"
DIGEST_PIN = re.compile(r"^\s*-?\s*image:\s*[\"']?\S+@sha256:[0-9a-f]{64}", re.MULTILINE)
IGNORE_LINE = re.compile(r"^#\s*coverage-ignore:\s*(\S+)")
COMPOSE = re.compile(r"^(docker-)?compose(-[\w.-]+)?\.ya?ml$")
# A dependency file's name, and the ecosystems in dependabot.yml that can cover it.
MANIFESTS = (
    (re.compile(r"^[^/]*requirements[^/]*\.txt$"), {"pip", "uv"}),
    (re.compile(r"^pyproject\.toml$"), {"pip", "uv"}),
    (re.compile(r"^uv\.lock$"), {"uv"}),
    (re.compile(r"^package\.json$"), {"npm"}),
    (re.compile(r"^(Dockerfile([.-][^/]*)?|[^/]+\.Dockerfile)$"), {"docker"}),
    (re.compile(r"^\.terraform\.lock\.hcl$"), {"opentofu", "terraform"}),
    (re.compile(r"^go\.mod$"), {"gomod"}),
)
PYTHON = {"pip", "uv"}


def committable(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"::error::couldn't list the repo's files with git ls-files ({error}); run this from inside a git work tree")
    return sorted({n for n in out.stdout.decode("utf-8", "replace").split("\0") if n and (root / n).is_file()})


def folder(path):
    """Dependabot's form of a file's folder: / or /a/b, with no trailing slash."""
    parent = str(pathlib.PurePosixPath(path).parent)
    return "/" if parent == "." else f"/{parent}"


def normalise(directory):
    directory = directory.strip()
    if not directory.startswith("/"):
        directory = "/" + directory
    return directory.rstrip("/") or "/"


def scalar(text):
    """A plain or quoted YAML scalar, with any trailing comment removed."""
    text = text.strip()
    if text[:1] in ("'", '"'):
        quote = text[0]
        end = text.find(quote, 1)
        return text[1:end] if end > 0 else text[1:]
    return re.split(r"\s+#", text, maxsplit=1)[0].strip()


def flow_list(text):
    text = re.split(r"\]\s*(#.*)?$", text.strip(), maxsplit=1)[0].lstrip("[")
    return [scalar(part) for part in text.split(",") if scalar(part)]


def parse_config(text):
    """Return (entries, ignores, errors): entries are dicts with ecosystem, folders and line; see the module docstring for the YAML subset understood."""
    entries, ignores, errors = [], [], []
    in_updates = False
    item_indent = None
    key_indent = None
    current = None
    in_directories = False

    def start_item(line_no):
        entry = {"ecosystem": None, "folders": [], "line": line_no}
        entries.append(entry)
        return entry

    def take_key(entry, key, value):
        nonlocal in_directories
        in_directories = False
        if key == "package-ecosystem":
            entry["ecosystem"] = scalar(value).lower() or None
        elif key == "directory":
            if scalar(value):
                entry["folders"].append(normalise(scalar(value)))
        elif key == "directories":
            if value.strip().startswith("["):
                entry["folders"].extend(normalise(d) for d in flow_list(value))
            elif not scalar(value):
                in_directories = True

    for line_no, raw in enumerate(text.splitlines(), 1):
        ignore = IGNORE_LINE.match(raw)
        if ignore:
            ignores.append(ignore.group(1).strip("/"))
            continue
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            errors.append(f"{CONFIG}:{line_no}: indented with a tab, which this check's parser doesn't read; use spaces")
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        is_dash = stripped == "-" or stripped.startswith("- ")
        if indent == 0 and not (is_dash and in_updates):
            # A top-level key: updates: starts the list, anything else ends it.
            in_updates = stripped.split("#", 1)[0].strip() == "updates:"
            current, in_directories, item_indent, key_indent = None, False, None, None
            continue
        if not in_updates:
            continue
        if is_dash and (item_indent is None or indent == item_indent):
            # A new update entry; its first key may sit on the same line as the dash.
            item_indent = indent
            current = start_item(line_no)
            in_directories = False
            rest = stripped[1:].lstrip()
            key_indent = indent + (len(stripped) - len(rest)) if rest else None
            match = re.match(r"^([\w-]+):(.*)$", rest)
            if match:
                take_key(current, match.group(1), match.group(2))
            continue
        if current is None or indent <= item_indent:
            continue
        if key_indent is None:
            key_indent = indent
        if is_dash:
            # A list item below a key: a folder if that key is directories, otherwise ignored (ignore:, groups and so on).
            if in_directories and indent >= key_indent:
                value = scalar(stripped[1:])
                if value:
                    current["folders"].append(normalise(value))
            continue
        if indent == key_indent:
            match = re.match(r"^([\w-]+):(.*)$", stripped)
            if match:
                take_key(current, match.group(1), match.group(2))
            else:
                in_directories = False
    return entries, ignores, errors


def ignored(path, ignores):
    return any(path == i or path.startswith(i + "/") for i in ignores)


def covered(coverage, ecosystems, folders):
    return any(eco in ecosystems and fnmatch.fnmatchcase(f, pattern) for eco, pattern in coverage for f in folders)


def candidate_folders(path):
    """The folders an entry may name to cover this file: its own, and for a file in a requirements/ folder, that folder's parent too."""
    own = folder(path)
    parts = pathlib.PurePosixPath(path).parts
    if len(parts) >= 2 and parts[-2] == "requirements":
        return [own, folder("/".join(parts[:-1]))]
    return [own]


def manifest_ecosystems(path, root):
    name = path.rsplit("/", 1)[-1]
    if COMPOSE.match(name):
        try:
            text = (root / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        return {"docker-compose"} if DIGEST_PIN.search(text) else None
    parts = path.split("/")
    if len(parts) >= 2 and parts[-2] == "requirements" and name.endswith((".in", ".txt")):
        return PYTHON
    for pattern, ecosystems in MANIFESTS:
        if pattern.match(name):
            return ecosystems
    return None


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    files = committable(root)
    problems = []

    manifests = []
    for path in files:
        if "/node_modules/" in f"/{path}":
            continue
        ecosystems = manifest_ecosystems(path, root)
        if ecosystems:
            manifests.append((path, ecosystems))
    workflows = [p for p in files if re.match(r"^\.github/workflows/[^/]+\.ya?ml$", p)]

    if CONFIG not in files:
        if manifests or workflows:
            found = [p for p, _ in manifests] + workflows[:1]
            print(f"::error::{CONFIG} is missing, but the repo has files Dependabot can keep current (for example {', '.join(found[:5])}); copy the baseline's dependabot.yml and adapt it")
            return 1
        print(f"OK: no {CONFIG} and nothing for Dependabot to keep current.")
        return 0

    entries, ignores, errors = parse_config((root / CONFIG).read_text(encoding="utf-8", errors="replace"))
    problems.extend(errors)
    if not entries:
        problems.append(f"{CONFIG} has no entries under a top-level updates: list (or this check's parser couldn't read them; see the limits in its docstring)")
    coverage = []
    for number, entry in enumerate(entries, 1):
        if not entry["ecosystem"]:
            problems.append(f"{CONFIG}:{entry['line']}: update entry {number} has no package-ecosystem")
        if not entry["folders"]:
            problems.append(f"{CONFIG}:{entry['line']}: update entry {number} ({entry['ecosystem'] or 'no ecosystem'}) names no directory or directories")
        coverage.extend((entry["ecosystem"], f) for f in entry["folders"])

    # Every manifest must be covered by an entry of one of its ecosystems.
    for path, ecosystems in manifests:
        if ignored(path, ignores):
            continue
        if not covered(coverage, ecosystems, candidate_folders(path)):
            kind = "pins an image by digest" if ecosystems == {"docker-compose"} else "is a dependency file Dependabot understands"
            problems.append(f"{path} {kind} ({' or '.join(sorted(ecosystems))}), but no entry in {CONFIG} of that ecosystem covers {folder(path)}; add it, or exempt it with a '# coverage-ignore: {path}' line")

    # Workflows need a github-actions entry for /.
    if workflows and not ignored(workflows[0], ignores) and not covered(coverage, {"github-actions"}, ["/"]):
        problems.append(f"{CONFIG} has no github-actions entry for /, so the workflows' pinned actions are never bumped")

    # Every named folder (without a glob) must still hold files: a removed app or service leaves a stale entry.
    folders_with_files = {"/"}
    for path in files:
        parts = path.split("/")[:-1]
        for depth in range(1, len(parts) + 1):
            folders_with_files.add("/" + "/".join(parts[:depth]))
    for eco, pattern in coverage:
        if not any(c in pattern for c in "*?[") and pattern not in folders_with_files:
            problems.append(f"{CONFIG}: the {eco} entry names {pattern}, which holds no files (removed? delete the line)")

    for problem in problems:
        print(f"::error::{problem}")
    if problems:
        print(f"{len(problems)} gap(s) in Dependabot's coverage.")
        return 1
    print(f"OK: {CONFIG} covers every dependency file ({len(manifests)} manifest(s){', plus workflows' if workflows else ''}; {len(coverage)} folder(s) across {len(entries)} entries).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
