# Release Snapshot Policy

## 1. Purpose

Release snapshot is a pre-upload checklist. It records what a control-layer version includes, what it excludes, current test evidence, known risks, and recommended commit / tag messages.

It never performs Git mutations by itself.

## 2. Suitable Snapshot Points

Recommended snapshot points:

1. RC-2.
2. RC-3.
3. RC-4.
4. RC-4.2.
5. RC-5.
6. Before bytedance_comp formal content development.
7. Before bytedance_comp submission.

## 3. Required Before GitHub Upload

Before any upload:

1. Evolution ledger updated.
2. Release snapshot generated.
3. Git status summary generated.
4. Tests passed.
5. Secret scan risk reviewed.
6. User approval recorded.

## 4. High-Risk Git Tasks

The following must be separate high-risk tasks:

```text
git add
git commit
git tag
git push
create GitHub release
```

The control layer must not auto-run these commands from a release snapshot.

## 5. Forbidden Upload Contents

Do not commit or upload:

1. `.env`
2. `token`
3. `credential`
4. `private`
5. secret files
6. business project private data
7. user privacy data

## 6. Snapshot Outputs

The snapshot command writes:

```text
runs/release-snapshots/<version>/release_snapshot.md
runs/release-snapshots/<version>/release_snapshot.json
runs/release-snapshots/<version>/git_status_summary.md
runs/release-snapshots/<version>/commit_message.txt
runs/release-snapshots/<version>/tag_message.txt
```

## 7. Approval Boundary

Snapshot generation means:

```text
ready for user review
```

It does not mean:

```text
approved to commit
approved to push
approved to tag
approved to release
```
