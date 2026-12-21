# 0024. Show a review handoff for verified work items

- Status: accepted
- Date: 2026-12-21

## Context

The [runner](../../src/wayfinder/runner.py) verifies implementation, but an
automated pass is not a guide for trying the changed behavior before committing.

## Decision

Allow an optional manual check with steps and an observable result in the
[reviewed work item](../../skills/wayfinder-worktrees/assets/work-item.md).
Save that check with the automated command in the
[approval summary](../../src/wayfinder/execution.py). Render the same
review card when an item passes and when reading progress later through
[status](../../scripts/helper.py). Keep manual instructions separate from the
runner's result and leave the approval and verification gates unchanged.

## Consequences

The handoff is available from any linked worktree without new files in the
implementation worktree or a separate dashboard. Existing handoffs can still
run without a manual check, and earlier approval summaries remain readable.
