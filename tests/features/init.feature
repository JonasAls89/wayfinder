Feature: Initialize a repository without overwriting existing setup

  Scenario: Preview setup without writing files
    Given a new repository directory
    When I preview Wayfinder initialization
    Then initialization succeeds
    And the repository directory remains empty

  Scenario: Preserve an existing hook configuration
    Given a repository with a custom hook configuration
    When I apply Wayfinder initialization
    Then initialization succeeds
    And the existing hook configuration is unchanged
    And the missing setup files are created
