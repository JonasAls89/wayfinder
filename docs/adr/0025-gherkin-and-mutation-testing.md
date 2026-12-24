# 0025. Gherkin and mutation testing

- Status: accepted
- Date: 2026-12-23

## Context

Gherkin makes user-visible behavior readable, and mutation testing checks
whether assertions detect changed behavior. Replacing the existing pytest
runner would divide fixtures and coverage between two suites.

## Decision

Run [Gherkin scenarios](../../tests/features/init.feature) with pytest-bdd in
the same [pytest suite](../../pyproject.toml) as the unit tests. Run mutmut
separately, locally or in [manually dispatched CI](../../.github/workflows/ci.yml),
so the existing coverage gate neither slows ordinary PRs with mutation runs
nor mistakes a coverage failure for a killed mutant.

Extend [the init workflow](../../skills/wayfinder-init/SKILL.md) with
[opt-in, stack-aware guidance](../../skills/wayfinder-init/references/testing.md),
not generated test infrastructure. This extends the reviewed setup boundary
from [ADR 0019](0019-repository-security-setup.md) without making Python's
toolchain a default for other projects.

## Consequences

Contributors can add executable examples without migrating low-level tests.
Mutation results are review evidence rather than a blanket score gate; see the
[testing guide](../TESTING.md) for running and interpreting them.
