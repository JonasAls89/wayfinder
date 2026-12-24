# Testing Wayfinder

Run `uv run --locked pytest` from the repository root. This runs the regular
pytest tests and the [Gherkin scenarios](../tests/features/init.feature), which
[pytest-bdd binds to Python steps](../tests/test_init_bdd.py). To run just the
scenarios, use `uv run --locked pytest --no-cov tests/test_init_bdd.py`.
Write user-visible behavior in [Gherkin](https://cucumber.io/docs/gherkin/reference/);
keep low-level checks in pytest. The [PR CI workflow](../.github/workflows/ci.yml)
requires 90% line coverage from the full suite.

Run mutation testing separately with [mutmut](https://mutmut.readthedocs.io/en/latest/):

```sh
uv run --locked --group mutation mutmut run --max-children 2
uv run --locked --group mutation mutmut results
```

For a focused run, append a quoted pattern such as `'wayfinder.scaffold*'` to
the first command. [mutmut's configuration](../pyproject.toml) targets `src/`,
runs the Gherkin and pytest tests without the line-coverage gate, and leaves
the [installed-plugin](../tests/test_plugin.py) and [npm](../tests/test_npm.py)
integration tests to ordinary CI. Those tests exercise external environments
rather than the in-process code mutmut instruments. Cached results are refreshed
when a dependency file such as a `.feature` file changes. Run the **CI** workflow
manually to include mutation testing; it is not a PR check and there is no
minimum mutation score. Inspect surviving and unreached mutants for missing
assertions or scenarios. Generated files under `mutants/` are [ignored](../.gitignore).

For another repository, use the [init testing guide](../skills/wayfinder-init/references/testing.md).
