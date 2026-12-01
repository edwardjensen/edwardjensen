#!/usr/bin/env bash
# Applies this checkout's GitHub rules to a repository: its rulesets (.github/rulesets/*.json, created or updated by name), its merge settings and Dependabot switches (.github/repository.json), each environment's settings and deployment policies (.github/environments/<name>.json, for any repo that keeps that folder) and its labels (.github/labels.json, created or updated by name). GitHub reads none of these files itself; this script is the only way they take effect.
# Compares before it writes: each thing is read from GitHub and compared with its file, and only what differs is sent, so a dry run says exactly what would change and a second run changes nothing. Nothing on GitHub that no file describes is deleted (an extra ruleset or label is reported and left alone); an environment's deployment policies are reconciled to exactly the listed ones.
# Eddie runs it, not Claude and not CI: it changes GitHub settings and needs a repository admin's gh login. Claude writes the JSON and checks the result read-only with `gh api repos/<owner>/<repo>/rulesets` and the like.
#
# Usage: scripts/github/apply-repo-rules.sh [owner/repo] [--apply]
#   owner/repo  the repository to apply to (default: the current repo, from gh repo view)
#   --apply     make the changes, after typing yes at a prompt; without it, a dry run that reads GitHub and prints what it would do, changing nothing
# Needs gh (signed in as a repository admin) and jq. Works with macOS's bash 3.2.
set -euo pipefail

APPLY=false
REPO=""
for arg in "$@"; do
  case "$arg" in
    --apply) APPLY=true ;;
    -h | --help) sed -n '2,10p' "$0"; exit 0 ;;
    -*) echo "Unknown option: $arg" >&2; exit 2 ;;
    *) REPO="$arg" ;;
  esac
done

command -v gh > /dev/null || { echo "gh is not installed" >&2; exit 1; }
command -v jq > /dev/null || { echo "jq is not installed" >&2; exit 1; }

cd "$(dirname "$0")/../.."
[ -n "$REPO" ] || REPO=$(gh repo view --json nameWithOwner --jq .nameWithOwner)
case "$REPO" in
  */*) ;;
  *) echo "Give the repository as owner/repo, not '$REPO'" >&2; exit 2 ;;
esac

TMP=$(mktemp)
TMP_HAVE=$(mktemp)
TMP_WANT=$(mktemp)
trap 'rm -f "$TMP" "$TMP_HAVE" "$TMP_WANT"' EXIT

# Every change goes through run(): it sends the change, or in a dry run only says what it would send. Either way it's counted for the summary.
CHANGE_COUNT=0
run() {
  CHANGE_COUNT=$((CHANGE_COUNT + 1))
  if $APPLY; then "$@"; else echo "    would run: $*"; fi
}

# Prints a short, indented diff of two JSON files with sorted keys: "GitHub" lines are what's there now, "file" lines what the file wants.
show_diff() {
  diff <(jq -S . "$1") <(jq -S . "$2") | sed -n 's/^</    GitHub:/p; s/^>/    file:  /p' || true
}

echo "Repository: $REPO"
echo "Rules from: $(pwd)/.github"
if $APPLY; then
  printf 'This changes GitHub settings on %s. Type yes to go on: ' "$REPO"
  read -r answer
  [ "$answer" = "yes" ] || { echo "Stopped; nothing changed."; exit 1; }
else
  echo "Dry run: reading GitHub, changing nothing (add --apply to make the changes)."
fi

echo "== Repository settings"
SWITCH_KEYS='["vulnerability_alerts", "automated_security_fixes"]'
if [ -f .github/repository.json ]; then
  # Only the keys in the file are compared and PATCHed; every other repository setting is left alone. The two Dependabot switches aren't repository fields, so they're applied through their own endpoints below.
  jq --argjson skip "$SWITCH_KEYS" 'with_entries(select(.key as $k | $skip | index($k) | not))' .github/repository.json > "$TMP"
  KEYS=$(jq -r 'keys | join(",")' "$TMP")
  CURRENT=$(gh api "repos/$REPO" --jq "{$KEYS}")
  CHANGES=$(jq -r --argjson have "$CURRENT" 'to_entries | map(select(.value != $have[.key])) | .[] | "\(.key): \($have[.key]) -> \(.value)"' "$TMP")
  if [ -n "$CHANGES" ]; then
    echo "- settings: update"
    while IFS= read -r line; do echo "    $line"; done <<< "$CHANGES"
    run gh api -X PATCH "repos/$REPO" --input "$TMP" --silent
  else
    echo "- settings: up to date"
  fi

  # Dependabot alerts first: security updates can't be on without them.
  WANT_ALERTS=$(jq -r '.vulnerability_alerts // empty' .github/repository.json)
  if [ -n "$WANT_ALERTS" ]; then
    if gh api "repos/$REPO/vulnerability-alerts" --silent > /dev/null 2>&1; then HAVE_ALERTS=true; else HAVE_ALERTS=false; fi
    if [ "$WANT_ALERTS" = "$HAVE_ALERTS" ]; then
      echo "- Dependabot alerts: up to date ($HAVE_ALERTS)"
    elif [ "$WANT_ALERTS" = "true" ]; then
      echo "- Dependabot alerts: update, false -> true"
      run gh api -X PUT "repos/$REPO/vulnerability-alerts" --silent
    else
      echo "- Dependabot alerts: update, true -> false"
      run gh api -X DELETE "repos/$REPO/vulnerability-alerts" --silent
    fi
  fi

  WANT_FIXES=$(jq -r '.automated_security_fixes // empty' .github/repository.json)
  if [ -n "$WANT_FIXES" ]; then
    # Any answer but a clear "enabled": true (including an error) counts as off.
    HAVE_FIXES=$(gh api "repos/$REPO/automated-security-fixes" 2> /dev/null | jq -r '.enabled // false' 2> /dev/null || true)
    [ "$HAVE_FIXES" = "true" ] || HAVE_FIXES=false
    if [ "$WANT_FIXES" = "$HAVE_FIXES" ]; then
      echo "- Dependabot security updates: up to date ($HAVE_FIXES)"
    elif [ "$WANT_FIXES" = "true" ]; then
      echo "- Dependabot security updates: update, false -> true"
      run gh api -X PUT "repos/$REPO/automated-security-fixes" --silent
    else
      echo "- Dependabot security updates: update, true -> false"
      run gh api -X DELETE "repos/$REPO/automated-security-fixes" --silent
    fi
  fi
else
  echo "- no .github/repository.json, skipped"
fi

echo "== Rulesets"
# A ruleset is compared on the keys its file holds (of name, target, enforcement, conditions, bypass_actors and rules), with each rule as {type, parameters} and a null parameters dropped. Rule order is compared as it is: GitHub returns the rules in the order they were sent.
# shellcheck disable=SC2016 # $want is a jq variable, not a shell one.
RULESET_NORM='(if has("rules") then .rules |= map({type, parameters} | with_entries(select(.value != null))) else . end) | with_entries(select(.key as $k | $want | index($k)))'
RULESET_KEYS='["name", "target", "enforcement", "conditions", "bypass_actors", "rules"]'
WANT_NAMES=""
EXISTING=$(gh api "repos/$REPO/rulesets" --paginate --jq '.[] | select(.source_type == "Repository") | [.id, .name] | @tsv')
for file in .github/rulesets/*.json; do
  [ -f "$file" ] || continue
  name=$(jq -r .name "$file")
  WANT_NAMES="$WANT_NAMES$name"$'\n'
  id=$(awk -F'\t' -v n="$name" '$2 == n { print $1 }' <<< "$EXISTING")
  if [ -z "$id" ]; then
    echo "- $name: create from $file"
    run gh api -X POST "repos/$REPO/rulesets" --input "$file" --silent
    continue
  fi
  want_keys=$(jq -c --argjson allowed "$RULESET_KEYS" '[keys[] | select(. as $k | $allowed | index($k))]' "$file")
  jq --argjson want "$want_keys" "$RULESET_NORM" "$file" > "$TMP_WANT"
  gh api "repos/$REPO/rulesets/$id" | jq --argjson want "$want_keys" "$RULESET_NORM" > "$TMP_HAVE"
  if [ "$(jq -cS . "$TMP_HAVE")" = "$(jq -cS . "$TMP_WANT")" ]; then
    echo "- $name (id $id): up to date"
  else
    echo "- $name (id $id): update from $file"
    show_diff "$TMP_HAVE" "$TMP_WANT"
    run gh api -X PUT "repos/$REPO/rulesets/$id" --input "$file" --silent
  fi
done
# Rulesets on GitHub that no file describes are reported, never deleted.
while IFS=$'\t' read -r id name; do
  [ -z "$id" ] && continue
  grep -qxF "$name" <<< "$WANT_NAMES" || echo "! ruleset '$name' (id $id) is on GitHub but in no file here; left alone"
done <<< "$EXISTING"

if [ -d .github/environments ]; then
  for ENV_FILE in .github/environments/*.json; do
    [ -f "$ENV_FILE" ] || continue
    ENV_NAME=$(basename "$ENV_FILE" .json)
    echo "== Environment: $ENV_NAME"
    # The settings are every top-level key in the file except deployment_policies. The environment PUT creates the environment if missing and replaces its protection rules wholesale; these files set no reviewers or wait timer. Secrets and variables are untouched.
    jq 'del(.deployment_policies)' "$ENV_FILE" > "$TMP"
    ENV_KEYS=$(jq -c 'keys' "$TMP")
    if ENV_HAVE=$(gh api "repos/$REPO/environments/$ENV_NAME" 2> /dev/null); then
      jq --argjson k "$ENV_KEYS" 'with_entries(select(.key as $x | $k | index($x)))' <<< "$ENV_HAVE" > "$TMP_HAVE"
      ENV_CHANGES=$(jq -r --slurpfile have "$TMP_HAVE" 'to_entries | map(select(.value != $have[0][.key])) | .[] | "\(.key): \($have[0][.key] | tojson) -> \(.value | tojson)"' "$TMP")
      if [ -n "$ENV_CHANGES" ]; then
        echo "- settings: update"
        while IFS= read -r line; do echo "    $line"; done <<< "$ENV_CHANGES"
        run gh api -X PUT "repos/$REPO/environments/$ENV_NAME" --input "$TMP" --silent
      else
        echo "- settings: up to date"
      fi
    else
      echo "- settings: create the environment with $(jq -c . "$TMP")"
      run gh api -X PUT "repos/$REPO/environments/$ENV_NAME" --input "$TMP" --silent
    fi

    WANT=$(jq -r '.deployment_policies[]? | [.type, .name] | @tsv' "$ENV_FILE")
    HAVE=$(gh api "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" --jq '.branch_policies[] | [.id, .type, .name] | @tsv' 2> /dev/null || true)
    echo "- deployment policies now:"
    if [ -n "$HAVE" ]; then awk -F'\t' '{ print "    " $2 " " $3 }' <<< "$HAVE"; else echo "    (none)"; fi
    while IFS=$'\t' read -r type name; do
      [ -z "$type" ] && continue
      if awk -F'\t' -v t="$type" -v n="$name" '$2 == t && $3 == n { found = 1 } END { exit !found }' <<< "$HAVE"; then
        echo "- keep $type $name"
      else
        echo "- add $type $name"
        run gh api -X POST "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies" -f name="$name" -f type="$type" --silent
      fi
    done <<< "$WANT"
    while IFS=$'\t' read -r id type name; do
      [ -z "$id" ] && continue
      if ! awk -F'\t' -v t="$type" -v n="$name" '$1 == t && $2 == n { found = 1 } END { exit !found }' <<< "$WANT"; then
        echo "- remove $type $name (id $id)"
        run gh api -X DELETE "repos/$REPO/environments/$ENV_NAME/deployment-branch-policies/$id" --silent
      fi
    done <<< "$HAVE"
  done
else
  echo "== Environments: no .github/environments/ folder, skipped"
fi

echo "== Labels"
if [ -f .github/labels.json ]; then
  HAVE_LABELS=$(gh api "repos/$REPO/labels" --paginate --jq '.[] | {name, color, description}' | jq -s .)
  while IFS= read -r label; do
    [ -z "$label" ] && continue
    name=$(jq -r .name <<< "$label")
    color=$(jq -r .color <<< "$label")
    description=$(jq -r '.description // ""' <<< "$label")
    have=$(jq -c --arg n "$name" 'map(select((.name | ascii_downcase) == ($n | ascii_downcase))) | first // empty' <<< "$HAVE_LABELS")
    if [ -z "$have" ]; then
      echo "- $name: create"
      run gh api -X POST "repos/$REPO/labels" -f name="$name" -f color="$color" -f description="$description" --silent
      continue
    fi
    # Colour compared without case; name and description exactly.
    LABEL_CHANGES=$(jq -r --argjson want "$label" '[["name", .name, $want.name], ["color", (.color | ascii_downcase), ($want.color | ascii_downcase)], ["description", (.description // ""), ($want.description // "")]] | map(select(.[1] != .[2])) | .[] | "\(.[0]): \(.[1] | tojson) -> \(.[2] | tojson)"' <<< "$have")
    if [ -z "$LABEL_CHANGES" ]; then
      echo "- $name: up to date"
    else
      echo "- $name: update"
      while IFS= read -r line; do echo "    $line"; done <<< "$LABEL_CHANGES"
      encoded=$(jq -rn --arg n "$(jq -r .name <<< "$have")" '$n | @uri')
      run gh api -X PATCH "repos/$REPO/labels/$encoded" -f new_name="$name" -f color="$color" -f description="$description" --silent
    fi
  done <<< "$(jq -c '.[]' .github/labels.json)"
  # Labels on GitHub that the file doesn't list (GitHub's defaults, the repo's area labels) are left alone.
else
  echo "- no .github/labels.json, skipped"
fi

if $APPLY; then
  if [ "$CHANGE_COUNT" -eq 0 ]; then echo "Applied: nothing to change."; else echo "Applied: $CHANGE_COUNT change(s) sent."; fi
else
  if [ "$CHANGE_COUNT" -eq 0 ]; then echo "Dry run: nothing to change."; else echo "Dry run: $CHANGE_COUNT change(s) would be made; nothing changed."; fi
fi
