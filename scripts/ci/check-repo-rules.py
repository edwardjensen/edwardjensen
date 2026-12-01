#!/usr/bin/env python3
"""Check the GitHub rules kept as code (.github/rulesets/, repository.json, environments/, labels.json) before anyone applies them.

Run from the repo root; standard library only (CI runs it with a bare python3). Exits 1 listing every problem:
  parse     every rules file is valid JSON of the expected shape
  check     every required status check a ruleset names is the name of a job in a workflow that runs on pull_request, so a ruleset can't demand a check that never reports (which would block every PR)
  env       an environment with custom branch policies lists at least one, each with a name and a type of branch or tag
  label     every label has a name and a six-digit hex colour, and no name appears twice (ignoring case)

Workflow parsing is a tolerant line scan, not a YAML parser: it reads the top-level `on:` block for `pull_request` and each job's `name:` (or its key when it has none). Keep workflows plain (block style) for it to see them.
"""
import json
import re
import sys
from pathlib import Path

problems = []


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        problems.append(f"{path}: parse: {error}")
        return None


def pull_request_job_names(workflows):
    names = set()
    for path in sorted(workflows.glob("*.y*ml")):
        lines = path.read_text().splitlines()
        triggers, in_on, in_jobs, job_key, job_names = set(), False, False, None, {}
        for line in lines:
            if re.match(r"^(on|\"on\"|'on'):\s*(\S.*)?$", line):
                in_on, in_jobs = True, False
                inline = line.split(":", 1)[1]
                triggers.update(re.findall(r"[a-z_]+", inline))
                continue
            if re.match(r"^jobs:\s*$", line):
                in_on, in_jobs = False, True
                continue
            if re.match(r"^\S", line):
                in_on = in_jobs = False
                continue
            if in_on:
                m = re.match(r"^\s{2}([a-z_]+):", line) or re.match(r"^\s{2}-\s*([a-z_]+)", line)
                if m:
                    triggers.add(m.group(1))
            if in_jobs:
                m = re.match(r"^\s{2}([A-Za-z0-9_-]+):\s*$", line)
                if m:
                    job_key = m.group(1)
                    job_names[job_key] = job_key
                    continue
                m = re.match(r"^\s{4}name:\s*['\"]?(.+?)['\"]?\s*$", line)
                if m and job_key:
                    job_names[job_key] = m.group(1)
        if triggers & {"pull_request", "pull_request_target"}:
            names.update(job_names.values())
    return names


def main():
    root = Path(".github")
    jobs = pull_request_job_names(root / "workflows")

    for path in sorted((root / "rulesets").glob("*.json")):
        ruleset = load(path)
        if not isinstance(ruleset, dict):
            continue
        if not ruleset.get("name") or not isinstance(ruleset.get("rules"), list):
            problems.append(f"{path}: parse: a ruleset needs a name and a rules list")
            continue
        for rule in ruleset["rules"]:
            if rule.get("type") != "required_status_checks":
                continue
            for check in rule.get("parameters", {}).get("required_status_checks", []):
                context = check.get("context")
                if context not in jobs:
                    problems.append(f"{path}: check: required check '{context}' is not a job in any workflow that runs on pull_request (jobs seen: {', '.join(sorted(jobs)) or 'none'})")

    repository = root / "repository.json"
    if repository.exists() and not isinstance(load(repository), dict):
        problems.append(f"{repository}: parse: expected a JSON object of repository settings")

    for path in sorted((root / "environments").glob("*.json")):
        env = load(path)
        if not isinstance(env, dict):
            continue
        policy = env.get("deployment_branch_policy") or {}
        if policy.get("custom_branch_policies"):
            listed = env.get("deployment_policies") or []
            if not listed:
                problems.append(f"{path}: env: custom branch policies are on but deployment_policies is empty")
            for item in listed:
                if not item.get("name") or item.get("type") not in ("branch", "tag"):
                    problems.append(f"{path}: env: each deployment policy needs a name and a type of branch or tag: {item}")

    labels_path = root / "labels.json"
    if labels_path.exists():
        labels = load(labels_path)
        if labels is not None and not isinstance(labels, list):
            problems.append(f"{labels_path}: parse: expected a list of labels")
        elif labels:
            seen = set()
            for label in labels:
                name = (label or {}).get("name", "")
                if not name:
                    problems.append(f"{labels_path}: label: a label has no name: {label}")
                    continue
                if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", str(label.get("color", ""))):
                    problems.append(f"{labels_path}: label: '{name}' needs a six-digit hex colour")
                if name.lower() in seen:
                    problems.append(f"{labels_path}: label: '{name}' appears twice")
                seen.add(name.lower())

    if problems:
        print("\n".join(problems))
        print(f"FAILED: {len(problems)} problem(s) in the GitHub rules kept as code.")
        return 1
    print("OK: the GitHub rules kept as code parse, and every required check is a pull-request job.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
