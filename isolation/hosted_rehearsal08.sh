#!/usr/bin/env bash
# Disposable, non-production worker. No registry login, no NAS or deployment target.
set -euo pipefail
[[ "$GITHUB_ACTIONS" = true && "$RUNNER_ENVIRONMENT" = github-hosted && "$RUNNER_OS" = Linux && "$RUNNER_ARCH" = X64 ]]
[[ "$GITHUB_EVENT_NAME" = pull_request && $(id -u) != 0 && ! -e /volume1 && ! -e /ssot ]]
worker=$(cd -P -- "$(dirname -- "$0")" && pwd)
runroot=$(mktemp -d "$RUNNER_TEMP/release08-lab.XXXXXXXX")
uid=$(id -u)
gid=$(id -g)
readonly worker runroot uid gid
readonly subject="tools/energy-market-ingest"
readonly prefix="/ssot/$subject"
export PYTHONDONTWRITEBYTECODE=1
/usr/bin/python3 -IBS "$worker/review_inputs08.py" "$GITHUB_WORKSPACE/source" "$runroot"
# An empty Linux scratch image, with the interpreter from the dedicated Ubuntu workstation.
mkdir -p "$runroot"/base/{bin,usr/bin,usr/lib,lib64,tmp,work,inputs,archives,result,etc,usr/share/zoneinfo}
ln -s /usr/bin/python3.12 "$runroot/base/usr/bin/python3"
ln -s usr/lib "$runroot/base/lib"
ln -s /usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2 "$runroot/base/lib64/ld-linux-x86-64.so.2"
printf 'fixture:x:%s:%s:fixture:/tmp:/bin/false\n' "$uid" "$gid" > "$runroot/base/etc/passwd"
printf 'fixture:x:%s:\n' "$gid" > "$runroot/base/etc/group"
image=$(tar -C "$runroot/base" -cf - . | docker image import -)
[[ "$image" =~ ^sha256:[a-f0-9]{64}$ ]]
sandbox=(docker run --rm --pull=never --network=none --read-only --cap-drop=ALL
         --security-opt=no-new-privileges --pids-limit=120 --cpus=2 --memory=1300m
         --user "$uid:$gid" --workdir /work --tmpfs /tmp:rw,noexec,nosuid,nodev,size=160m,mode=1777
         --env RELEASE_LAB_ONLY=yes --env HOME=/tmp --env PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
         --env LC_ALL=C.UTF-8 --env OMP_NUM_THREADS=1 --env OPENBLAS_NUM_THREADS=1
         --env PATH=/usr/bin:/bin --env PYTHONDONTWRITEBYTECODE=1 --env TMPDIR=/tmp)
for dir in /usr/lib/x86_64-linux-gnu /usr/lib/python3.12 /usr/share/zoneinfo /usr/bin/python3.12; do
    test -e "$dir"
    sandbox+=(--mount "type=bind,src=$dir,dst=$dir,readonly,bind-recursive=disabled")
done
sandbox+=(--mount "type=bind,src=$worker,dst=/work,readonly,bind-recursive=disabled"
          --mount "type=bind,src=$runroot/payload,dst=/inputs,readonly,bind-recursive=disabled"
          --mount "type=bind,src=$runroot/cache,dst=/archives,readonly,bind-recursive=disabled")
# Build with no application mount. No registered container or service gets touched.
"${sandbox[@]}" --mount "type=bind,src=$runroot/built,dst=/result" \
  "$image" /usr/bin/python3 -IBS /work/offline_worker08.py build
# A different reader receives only the approved source and freshly measured environment.
"${sandbox[@]}" --mount "type=bind,src=$runroot/app,dst=$prefix,readonly,bind-recursive=disabled" \
  --mount "type=bind,src=$runroot/built/python,dst=$prefix/.venv,readonly,bind-recursive=disabled" \
  "$image" "$prefix/.venv/bin/python" -IB /work/offline_worker08.py test
"${sandbox[@]}" "$image" /usr/bin/python3 -IBS /work/offline_worker08.py recovery
printf '%s\n' 'RELEASE08_REHEARSAL=PASS production=UNTOUCHED release=HOLD'
