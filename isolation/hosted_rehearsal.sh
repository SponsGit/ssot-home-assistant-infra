#!/bin/bash
# Invoked solely on a private mount namespace of a disposable hosted CI runner.
set -euo pipefail
test "${GITHUB_ACTIONS:-}" = true
test "${RUNNER_ENVIRONMENT:-}" = github-hosted
test "$(id -u)" = 0
test "$(readlink /proc/self/ns/mnt)" != "$(readlink /proc/1/ns/mnt)"
test "$PWD" != /ssot
umask 077
trial=$(mktemp -d /tmp/isolation-ci.XXXXXXXX)
export ISOLATED_FIXTURE="$trial"
cd "$trial"
for dir in cold archive recovery; do
  mkdir "$dir"
  mount -t tmpfs -o size=32m,nodev,nosuid,noexec,mode=0700 tmpfs "$dir"
done
mkdir -p cold/.git/logs/refs cold/scripts cold/logs
printf 'one\ntwo\n' > cold/.git/logs/refs/stash
for i in {1..20}; do
  d=cold/.git/worktrees/$i
  mkdir -p "$d/logs"
  for f in index HEAD gitdir commondir logs/HEAD; do
    printf 'synthetic\n' > "$d/$f"
  done
done
printf 'fixture\n' >cold/scripts/task
mount -o remount,ro cold
mkdir -p service output
mount --bind cold service
mount -o remount,bind,ro service
mount --bind output service/logs
python3 -BS - <<'PY'
import errno
from pathlib import Path
for item in ['service/scripts/task','service/.git/HEAD','service/.git/refs.lock','service/untracked']:
    try:
        with open(item,'ab'):
            raise RuntimeError('writable code or refs')
    except OSError as exc:
        assert exc.errno==errno.EROFS
Path('service/logs/test').write_text('fixture')
assert Path('output/test').read_text()=='fixture'
PY
cd "$OLDPWD"
python3 -BS hosted_rehearsal.py
