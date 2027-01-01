# DSM Git isolation • select the actual release

**[RELEASE-12 · DSM10.2 · actuele certificering](RELEASE_12.md) · RELEASE_HOLD**

Voor de oorsprong van de private invoer vervangt de expliciete actuele
eigenaarstoets de oorspronkelijke veld-voor-veldprocedure. Het eerdere
runtimebewijs en de bestaande koude herstelkaart blijven van kracht.
Stop bij elk eerder certificaat of enige werkelijke bronafwijking.


**[RELEASE-10 · DSM10.1 · actuele herstelkaart](RELEASE_10.md) · RELEASE_HOLD**

De bron voor beide nieuwe Python-bomen is de onafhankelijk opgebouwde omgeving.
Start geen oorspronkelijke container als herstel. Bij actuele datadrift geldt
uitsluitend de bevroren, onafhankelijk beoordeelde route. De eerdere procedure
met historisch Python-bewijs is vervallen. Oudere instructies hieronder zijn
uitsluitend historisch.

# Synology release isolation • HOLD • operator copy for a later approved window

This kit is for review. Every command below requires the gates of its own phase.
CONTROL must issue the first host instruction separately after review. No approvals,
live profiles, credentials or NAS paths ship here. Run from an out-of-band host
terminal independent of the development service. Never batch the phases.
The tools do not grant rights. A digest binds bytes to an external decision. A
person with host administration can forge local inputs. Two-person review of the
private evidence, expiry and immutable change journal remains mandatory.

## 1. Freeze the exact contract

Use the paired [product checklist](https://github.com/SponsGit/ssot-home-assistant/pull/296).
Record the unchanged production SHA and both original refs, change record, exact
image IDs, recoverable original IDs and five retained identities. Reuse accepted
host evidence. Review missing service details privately in the deployment source.
Hold on missing definitions, secrets in arguments, unknown entrypoints, image
volumes, capabilities, unrepresented aliases/IP/DNS, resources, labels required
by tooling, environment differences, health checks, unsupported ACLs, ports or
startup behavior. Compare every non-bind option with the signed old profile.
The CLI checks a subset of Docker fields and environment **names** only.

Use a separately reviewed immutable kit, trusted real paths and dedicated private
control directories outside all binds. Root and the release principal each own a
0700 directory and single-link 0600 copies of their own plan and permits. Require
the same plan bytes in both contexts. Pins come through an authenticated external
channel. For the cold trial use a separate isolated recovery host with approved
GNU tar, ACL/xattr support and private encrypted storage. Require Linux Python
3.10+, Git with path-format, trusted Docker CLI at the absolute path in boundary.py,
matching DSM engine options and working host PID mapping. Use one root change
directory across all roles. No ambient Git, Docker or Python overrides.

In an offline review checkout, the synthetic template emits placeholder values
and intentionally inert service definitions. Never use its image IDs or launch
arguments on the host.

~~~sh
cd isolation
python3 -BS fixture.py
python3 -BS -m unittest -q test_isolation test_recovery
bash -n hosted_rehearsal.sh
~~~

`hosted-workflow.yml.example` is inactive. Only an authorized maintainer
may submit the reviewed file as `.github/workflows/release-boundary.yml` for one
GitHub-hosted pull-request job. The private mount namespace, tmpfs, GNU tar,
writable child mount, denied code/ref writes and complete cold restore fixture
require a disposable Linux runner. Never invoke that rehearsal on the NAS.
The simulated engine does not exercise a live Docker daemon. An isolated
non-production equivalent-image trial, with synthetic dependencies and blocked
production egress, remains a separate gate.

For future commands use a trusted owner shell. The variables KIT, CTL, PLAN_PIN,
VAULT_PIN, TICKET, WITNESS and ID refer to approved absolute kit directory,
private control directory, external hashes and exact candidate ID respectively.
Export these privately per phase. Set no defaults for missing receipts. Files
in KIT must be immutable to both consumers and the technical writer.

~~~sh
set -eu
umask 077
: "${KIT:?reviewed kit}" "${CTL:?private control directory}" "${PLAN_PIN:?external plan pin}"
cd "$KIT"
py() { env -i PATH=/usr/local/bin:/usr/bin:/bin LC_ALL=C /usr/bin/python3 -BS "$@"; }
gate() { phase=$1; shift; py boundary.py "$phase" "$CTL/plan.json" --pin "$PLAN_PIN" "$@"; }
gate spec
~~~

Plan format follows fixture.py. Supply full SHA-1 at sha and SHA-256 at change,
previous and release as disjoint physical directories, writer_uid dedicated and
unshared, dormant as name to full-ID map. Require actual current immutable image
IDs. Fill each role from the private reviewed inventory, including host bindings
and ports, startup vector, workdir, network, port_map, env_names, exact
restart policy, old ID and three collision-free names. Authorize only private
non-symlink env files outside both trees and all user homes. Docker reads those
directly. Keep secret values out of the contract, command and reports. Approve
a local read-only image, unchanged effective user and group, supplementary
groups, NNP-compatible startup and existing service connectivity. Abort if the
restricted create vocabulary cannot express full parity. No legacy launcher.

## 2. Capacity, escrow, archive and cold restore

First obtain separate storage approval. Use cold, writer-fenced, read-only
snapshots with one consistent cut, one mount per unit, no child mounts, aliases,
live devices, sparse checkout surprises or sockets. A directory per cold unit
comes from an approved snapshot or a vendor-supported offline export on the
recovery system. Do not copy a running Docker data root. A missing upper-layer
view or stash object blocks completion. Preserve SSH identity through the
owner's opaque private recovery mechanism. No operator prints, regenerates or
opens key files. Use independently recoverable encrypted storage before any
archive step. Prove escrow from durable custody on a new session, then exercise
recovery with that custody. Keep Encryption HOLD on any missing receipt.

The private vault JSON has coverage {"registrations":20,"stashes":2,"inactive":5,"active":3,"accessible":8,"deferred":12},
units keyed by short lowercase IDs with sealed (absolute cold directory),
expected (exact size output) and covers (a list); destination and restore
are fresh empty 0700 directories on separate devices away from every source;
free_quota maps each destination path to bytes, margin is positive bytes.
Classes are checkout, active_worktrees, shared_stashes, temporary_contexts, executor, admin, normalizer, service_volumes, ssh_identity, runtime, config, images, private_restore, dsm, evidence.
Keep exactly one checkout unit rooted where .git is a physical directory.
It includes the complete object store, reflogs, indexes, unpushed refs,
working changes, ignored and untracked material. No exclusions. Check all
20 linked indexes and both stash reflog entries. Require separate private
crosswalk for the eight visible trees, twelve inaccessible contexts including
W15, all old container layers, volumes, images, environment recovery, package
versions, scheduler configuration and output, network and host ACL exports.
A missing or stale context requires reconciliation before archive. Existing
sealed evidence may instead have covers ["evidence"], external_pin and
independent_restore, without a sealed path. The earlier archive with a lost
key cannot satisfy that exception. Preserve it separately under HOLD.

~~~sh
py vault.py size "${COLD_UNIT:?approved metadata-only snapshot}"
py vault.py budget "$CTL/vault.json" --pin "${VAULT_PIN:?approved inventory}"
~~~

Reserve logical bytes plus 64 KiB per inode entry plus 1 MiB per unit,
plus the signed margin on **each** destination. Check snapshot COW headroom,
quotas, concurrent growth, other workloads, sustained memory pressure and
active swap-out separately. A quota or free-space estimate is provisional.
Preserve existing snapshots and partial outputs on any failure. A new approved
attempt uses fresh destinations. No overwrite or cleanup. Owner-approved
archive and restore each require a different private permit with stage, plan
(vault SHA-256), witness (null for archive, pinned receipt for restore),
not_before and until (UTC epoch, at most one hour), plus independent evidence
hashes for nonvolatile_escrow, cold_writers, private_encrypted_volumes and
scope_review. Reconfirm encrypted destinations and free space at restore.

~~~sh
py vault.py archive "$CTL/vault.json" --pin "$VAULT_PIN" --permit "$CTL/archive.json" --ticket "${TICKET:?archive permit}"
~~~

Escrow inventory.json and its external hash before a separate restore approval.

~~~sh
py vault.py restore "$CTL/vault.json" --pin "$VAULT_PIN" --witness "${WITNESS:?escrowed inventory hash}" --permit "$CTL/restore.json" --ticket "${TICKET:?restore permit}"
~~~

The restore compares counts, hashes, source, recovered data and administrative
entries. Validate effective Synology ACL/inheritance outside GNU tar. Verify
offline Git object closure, both stash parents plus untracked third parents,
worktree pointers, conflicts, private data and image boot in a disconnected
recovery namespace. Require a second restore with durable custody before
recording the independent recovery decision. Preserve both receipts externally.
Neither the inventory nor a declared scope proves application completeness.

## 3. Writer and immutable staging

The owner separately approves and provisions a dedicated DSM technical account
and protected parent. Deny consumers create, modify, delete, rename, ACL and
ownership changes on the full chain. Check inherited DSM rights on new files,
ancestor replacement, group and effective UID overlap, network exports, aliases,
recursive submounts, hard links and container root. Check tracked symlink
destinations including interpreter links inside the image. Home, state, old
worktrees, credentials and writable inputs must be disjoint from the new
release in both directions. No Git data, imports, activation, trusted flags or
guard inputs under writable state. Require effective-deny evidence on a twin.
The technical writer has no GUI, general SSH, engine or application rights.
Keep host break-glass separate. Freeze all release writers during the handoff.

Use the writer's private control directory and dedicated UID for this block.
Require canonical HTTPS with a pre-existing, root-protected noninteractive
read-only credential broker at /usr/local/libexec/ssot-github-reader for private access.
Stage permit contains plan, scope stage, not_before, until (epoch seconds
at most 900 apart), and external SHA-256 values for identity, backup, restore
and review. Use a new absent physical checkout path under the dedicated
writer-owned parent. Confirm SHA upstream before clone and after checkout.

~~~sh
py release.py stage "$CTL/plan.json" --pin "$PLAN_PIN" --permit "$CTL/stage.json" --ticket "${TICKET:?stage permit}"
py release.py audit "$CTL/plan.json" --pin "$PLAN_PIN"
~~~

Repeat audit after preparing approved ignored dependencies. Stage creates
empty .env placeholders and state directories. Overlay the old private
configuration read-only. Verify tracked venv entries, absolute activation
paths, interpreter ABI, executable bits, packages and console scripts at
/ssot. Preserve the checked-in bytes. If extra dependencies are necessary,
require an independently pinned compatible immutable offline set. Hold on any
dirty index, broken link, ignored executable overlay, Git redirect, linked
worktree, unknown config or alternate access path. Run the existing guard as
the effective scheduler account on the isolated twin. The source must stay
clean with optional locks off. Keep Git and SSH admin credentials outside
consumer contexts.

Use the existing code SHA for the isolation window. The writer inspects
origin in a fresh directory. Future changes require a fresh authorized target
and updated profiles for rotation between two already hardened checkouts.
The initial legacy profile is valid for this baseline alone. Retain the old
checkout and fence every historical path throughout.

## 4. Prepare one stopped candidate per role

Return to the root control directory and its identical plan after separately
authorizing this phase. Preflight checks both old and new SHA pins, sources,
ownership, dormant identities and engine. Review the exact boundary.layout
matrix against external ACL and application evidence.

~~~text
STATE = {
    'executor': ['runtime-data/energy_market/logs', 'runtime-data/energy_registration/logs', 'runtime-data/em_allocator',
                 'runtime-data/live_charging_registration/logs'],
    'admin': ['runtime-data/charging_admin'],
    'normalizer': [PROJECT + '/runtime-data'],
}
~~~

These are writable subdirectories under /ssot. Keep the existing live state
sources, atomic rename, inherited ownership and lock behavior. Executor
also needs the existing development home and exclusive archive directory
at /var/lib/ssot/raw. Verify effective RAW_ARCHIVE_ROOT after both config
sources and historical continuity. Hold if current placement cannot be
represented. Never mask the tracked raw subtree. Protect flags on read-only
parents. Admin reads the vehicle state directory. Keep temporary locks local
to one executor. DSM host output stays external. Check hardlinks, crossed
writer aliases, nested mounts, ownership and missing directories.
Keep /tmp, application scratch, caches and Python temporary storage private.
Review durable data in writable layers before switch.

SSH identity, configuration, authorized access and HA input are read-only
candidate binds. Require parity on an isolated twin including startup under
no-new-privileges. Stop on any attempted key initialization, write-dependent
authentication, unexpected privilege or unapproved required argument.
Retain existing development home and VS Code state. Keep old contexts
inactive. The previous direct management-endpoint evidence is closed.

~~~sh
gate preflight
~~~

Each mutation needs a fresh independently approved private permit. JSON fields
scope (phase), role, candidate (null for prepare, otherwise full replacement ID),
plan (plan pin), not_before and until (UTC epoch, max 900 seconds), evidence
(object with exactly backup, restore, identity, paths, ssh, network, dependencies, locks, capacity, dsm, rollback, writers, review).
Values are nonzero SHA-256 receipts matched independently against the journal.
One root-owned directory lock excludes concurrent scripts. Also exclude other
engine administrators. Never derive approval from the fixture. Record each
full ID privately. After interrupted create reconcile by candidate name and
identity. Use verify before deciding whether to resume. Never create an
additional candidate after an uncertain result.

~~~sh
: "${ROLE:?single role}" "${TICKET:?prepare ticket}"
gate prepare --role "$ROLE" --permit "$CTL/$ROLE.prepare.json" --ticket "$TICKET"
~~~

Independently compare the full approved engine contract and port assignments.
Require all three candidates created, stopped and fenced before switching.

~~~sh
with_id() { gate "$1" --role "${ROLE:?}" --candidate "${ID:?}" --permit "$CTL/$ROLE.$1.json" --ticket "${TICKET:?fresh phase permit}"; }
with_id verify
~~~

## 5. Separate development

Independent canonical clones per lane, independent common dirs, no alternates,
no shared inodes or parent repository discovery. Use the paired product
instructions. Preserve dirty and detached work in place and recover private
artifacts into separate inert directories. Keep host management outside
Remote SSH. Development login may not change runtime markers, trusted probe
inputs, package imports, Git metadata or writer credentials. Check effective
access for every process, including interactive group changes. Keep both
stashes and every historical registration.

## 6. Handover one identity at a time

Require an out-of-band recovery terminal independent of the development
service. Fence other launches and write leases. Use observed quiet boundaries
for each consumer including the daily pipeline, host wrappers, broker and
web clients. Require no running cycle, queued retry or active writer, intact
flags, known lock owner and no in-flight transaction. Docker stop may escalate
after 60 seconds. Never use stop to drain a business transaction. Insufficient
window, an unbounded warmup or the absence of a natural gap is HOLD.
Rehearse role startup including SSH reconnect first. Keep scheduler definitions
and task policies frozen.

Switch admin, normalizer, then executor, individually. The subscriber may write
at startup. Require separate authority covering that effect, validated broker
session and replay behavior. Require fresh permits. Keep the executor last.
Require out-of-band access before losing the existing SSH session. No host
restart during intermediate states. The old policy is fenced before stopping.
The saved name preserves the original. The replacement acquires the service
name and starts only after exclusive exit. The original policy transfers to
the new identity. A repeated successful switch checks identities. An ambiguous
result is HOLD.

~~~sh
with_id switch
~~~

## 7. Validate before the next role

~~~sh
gate validate --role "$ROLE" --candidate "$ID"
~~~

Require unchanged old ID stopped with restart disabled, one running new ID,
correct policy and exact mappings, effective mount flags from the same PID,
actual worker UID and groups, expected ports, routing and service health.
The executor checks default guard variables, current SHA, Bash epoch,
wrapper syntax, interpreter and imports. Independent evidence is required for
authentication, connectivity and effective worker deny. Abort on any drift.

## 8. DSM and business continuity

Use existing normal activity only. Require sustained successful independent
cycles for 10, 12 and 13, correct source SHA, fresh observations, lock
exclusivity, advances in durable registrations and no unexpected ownership
or energy change. Check stdout, stderr when naturally available, start/stop
times, exits, database timeouts and processing. Keep cleanup disabled and
HOLD intact. Exercise early-wrapper failures solely in a private rehearsal.
Require admin preference continuity, cache freshness, normalizer subscription
health and existing HA/MQTT/PostgreSQL success evidence. TCP reachability
alone cannot confirm authentication. No publications, test sessions, worker
invocations or forced refreshes. Use the paired product acceptance table.

## 9. Development access

The owner reconnects to the pinned host with the established Windows identity
and strict host verification. Validate VS Code Remote SSH with a private
independent clone, same remote account, extension home and repository tools.
Check for elevation and release credential routes. Close with signed owner and
CONTROL evidence only after every consumer and scheduler gate passes.

## 10. Stop or roll back

On HOLD use the private journal to identify the last completed action. Reverse
the affected roles in reverse switch order with one rollback-specific permit
each. Require stable peers, original policy and SHA, fenced writers and
the absence of another live owner. Keep release and state mounts intact.

~~~sh
with_id rollback
~~~

The replacement loses automatic restart first. Stop and verify clean exit,
restore the reserved candidate name, restore the original name and start
the exact old ID before restoring its policy. Stopped replacements stay
retained with restart disabled. An unchanged original can be recognized
idempotently. Reconcile renamed, restarting, unhealthy, forcibly stopped or
missing objects by independent inspection. An unclean exit or drift may
require a separately approved manual recovery. Keep both contexts on HOLD.
Check ports, DNS, authentication and subscriptions again. Repeat role acceptance
on the original baseline. The original directory has its prior exposure, so
keep external access fenced and #285 blocked. Never restore old state over
newer logs, locks, telemetry, database results or accepted sessions. Rollback
covers service identity, binds, name and policy. Cold data recovery is a
separate offline procedure.


## Evidence labels and exceptions

The test receipt distinguishes the 17 local synthetic tests (including actual
archive and restore of miniature artificial files with the device numbers
and snapshot flags simulated) from the physical mount rehearsal awaiting
GitHub authorization. All host results are unverified. Confirm the trusted
client and matching service profiles in a disposable twin. Check DSM ACLs and
NAS-specific inherited xattrs in a separate offline restore. Mark W15 as
unresolved until the independent crosswalk proves the contents of the
original temporary context. Automated registration counts, budget acceptance
and two SHA-256 receipts are necessary preliminary checks. The external
decision covers the actual recovery scope, escrow, effective identities and
all observed workloads. Never publish receipts with private service IDs.

A default host profile has no extra capabilities or shared namespaces. Compare
startup, supplementary groups, effective binds, routes, health checks, local
tmp, restart behavior after a cold rehearsal and minimum deployment privileges
under both consumer and task identities. In particular no-new-privileges can
alter sudo and setuid behavior. Confirm Remote SSH startup and all legitimate
DSM tasks in the isolated lab. Unsupported host options require reviewed code
and a revised fixture.

The atomicity unit is one engine operation against the approved identity.
Engine policy updates and renames are sequential. A lost client reply can mean
that the operation completed. Never assume a timeout left the source running.
Record identity and lifecycle privately before using the next phase. Only
expected exits with no OOM and no unexpected restart count qualify. On a
forced exit or unexpected restart, require manual reconciliation under a new
approval. A restart policy change cannot fence a second launch by an external
administrator. Reject any conflicting host job, updater or competing manager.
