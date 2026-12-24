from pytest_bdd import given, scenarios, then, when

from scripts.helper import main

scenarios("features/init.feature")


@given("a new repository directory", target_fixture="repository")
def new_repository(tmp_path):
    return tmp_path


@given("a repository with a custom hook configuration", target_fixture="repository")
def repository_with_hooks(tmp_path):
    (tmp_path / ".pre-commit-config.yaml").write_text("repos: []\n")
    return tmp_path


@when("I preview Wayfinder initialization", target_fixture="exit_code")
def preview_initialization(repository):
    return main(["init", "--path", str(repository), "--dry-run"])


@when("I apply Wayfinder initialization", target_fixture="exit_code")
def apply_initialization(repository):
    return main(["init", "--path", str(repository)])


@then("initialization succeeds")
def initialization_succeeded(exit_code):
    assert exit_code == 0


@then("the repository directory remains empty")
def repository_is_empty(repository):
    assert not list(repository.iterdir())


@then("the existing hook configuration is unchanged")
def hook_configuration_is_unchanged(repository):
    assert (repository / ".pre-commit-config.yaml").read_text() == "repos: []\n"


@then("the missing setup files are created")
def missing_setup_files_are_created(repository):
    for path in ("AGENTS.md", ".github/dependabot.yml", ".github/zizmor.yml"):
        assert (repository / path).is_file()
