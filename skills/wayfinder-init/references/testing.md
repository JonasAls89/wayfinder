# Gherkin and mutation testing during init

1. For each requested package, identify its package manager, current test
   runner, test command, source layout and CI. Preserve existing tests and
   runners where compatible. If the stack has no tests or the runner choice is
   unclear, confirm it before proposing tools. For non-Python stacks, verify a
   compatible [Gherkin runner](https://cucumber.io/docs/installation/) and
   mutation tool against their official docs before naming commands.
2. For Python projects using pytest, propose
   [pytest-bdd](https://pytest-bdd.readthedocs.io/en/latest/) as a test dependency.
   Pair one `.feature` file describing real behavior with pytest step definitions
   bound to the scenarios. Use the existing test command to run both scenarios
   and unit tests. Propose [mutmut](https://mutmut.readthedocs.io/en/latest/) as an
   opt-in development dependency. Scope `source_paths`, test selection and
   `also_copy` inputs to the target package. Keep coverage gates on the ordinary
   run, not the mutation run: when using pytest-cov, pass `--no-cov` through
   mutmut's `pytest_add_cli_args`. Ignore its `mutants/` directory. For uv
   projects with an optional `mutation` dependency group, the command is
   `uv run --locked --group mutation mutmut run`.
3. Show the proposed manifest and lockfile, scenario, configuration, commands
   and any CI edits before applying them. Confirm dependency installation and
   check execution separately. Use the target package's own tools in its
   directory, not the plugin's environment. Keep mutation runs manual or
   scheduled at first; do not make them pre-commit or required PR checks.
4. Verify that the normal test command collects and passes the scenario and
   the existing suite, and run a focused mutation check to confirm it reports
   outcomes. If any step is declined or blocked, identify which commands were
   not run and how the user can run them. The baseline helper does not generate
   test files, manifests or workflows on its own.
