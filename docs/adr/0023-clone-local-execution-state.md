# 0023. Share clone-local execution state

- Status: accepted
- Date: 2026-12-20

## Context

Linked worktrees need to see the same approved backlog and execution progress.
The [handoff validator](../../src/wayfinder/execution.py) requires regular
tracked documents from an exact reviewed commit. Sharing an ignored checkout
folder or symlinking `docs/work/` would not preserve that contract.

## Decision

[Resolve](../../src/wayfinder/execution.py) `wayfinder/execution/` relative to
Git's common directory for approvals, the mutation lock, ownership, run state
and logs. Save the approved backlog summary in the same atomic record as the
approval. The [read-only status command](../../scripts/helper.py) combines that
summary with the matching snapshot's saved run state, independent of the calling
worktree's files and `HEAD`.

[Worktree proposals](../../src/wayfinder/worktrees.py) use the main checkout to
derive a stable location; generated briefs remain worktree-local. Keep the
reviewed Markdown handoff in `docs/work/` and keep validation against committed
inputs before execution. This supersedes [ADR 0021](0021-complete-wayfinder-rename.md)
only for placement of shared execution records.

## Consequences

State is local to one clone, without symlink setup. Old checkout-local records
are neither read nor changed. Fresh approval is required, and existing unowned
worktrees and branches remain explicit collisions.
