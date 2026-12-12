#!/bin/bash
# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
# check_privacy.sh -- no personal data in the files of the repository (REQ-Cryptex-F-Distribution-0004).
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
EXTRA=""
usage() { cat <<'USAGE'
usage: check_privacy.sh [-h|--help] [--patterns FILE]

Searches every file of the repository (tracked, or not yet tracked and not ignored; never out/, build/ or .git) for personal data and fails if
it finds any: the home directory and the user name of the machine, the name and the e-mail address of `git config` AND of every commit's author
and committer (so that an earlier identity stays searched for after `git config` changes), and any path starting with /home/ or /Users/. The
patterns are taken from the machine at run time, so that this tool does not contain what it looks for. The one word it never searches for is the
maker mark, ErnstTechnik, which belongs in the files (REQ-Cryptex-F-Distribution-0004) even when it is also the name in `git config`.
  --patterns FILE   more patterns, one per line, searched as plain text without regard to case (for the CI, which has no git identity)
Exit status: the number of files that contain something (0 = clean); 2 for a usage error.
Example:  tools/check_privacy.sh
USAGE
}
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0;;
    --patterns) EXTRA="$2"; shift 2;;
    *) echo "check_privacy.sh: unknown option '$1' (try -h)" >&2; exit 2;;
  esac
done
cd "$REPO" || exit 2
patterns=("/home/" "/Users/")
MARK="ErnstTechnik"                                                             # the maker mark: public, in every file's copyright line
add() { [ ${#1} -ge 4 ] && [ "${1,,}" != "${MARK,,}" ] && patterns+=("$1"); }
add "$HOME"; add "$USER"
if git rev-parse --git-dir >/dev/null 2>&1; then
  while IFS= read -r line; do                                                   # e-mail addresses whole, names word by word
    case "$line" in *@*) add "$line";; *) for w in $line; do add "$w"; done;; esac
  done < <({ git config user.email; git config user.name; git log --all --format='%ae%n%ce%n%an%n%cn'; } | sort -u)
else
  echo "check_privacy.sh: not a git repository (or git fails): nothing can be listed" >&2; exit 2
fi
[ -n "$EXTRA" ] && while IFS= read -r line; do [ -n "$line" ] && patterns+=("$line"); done < "$EXTRA"
args=(); for p in "${patterns[@]}"; do args+=(-e "$p"); done
bad=0
while IFS= read -r f; do
  case "$f" in out/*|build/*|.git/*|tools/check_privacy.sh) continue;; esac     # this tool names the generic patterns
  [ -f "$f" ] || continue
  if grep -IniF "${args[@]}" "$f" > /tmp/check_privacy.$$ 2>/dev/null; then
    echo "FAIL  $f contains personal data:"; sed 's/^/        /' /tmp/check_privacy.$$ | head -3; bad=$((bad+1))
  fi
done < <(git ls-files -co --exclude-standard)
rm -f /tmp/check_privacy.$$
[ $bad -eq 0 ] && echo "check_privacy.sh: clean (%d patterns)" | sed "s/%d/${#patterns[@]}/"
exit $bad
