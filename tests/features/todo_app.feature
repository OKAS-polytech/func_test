Feature: CUI TODO List Application
  As a user
  I want to manage my tasks through a command-line interface
  So that I can keep track of my work

  Scenario: Add a new task
    Given the application is started
    When I add a task with title "Buy milk"
    Then I should see "Buy milk" in the task list
    And the task "Buy milk" should be "undone"

  Scenario: List all tasks
    Given the application is started
    And I have a task "Finish report" with status "undone"
    And I have a task "Call mom" with status "done"
    When I list the tasks
    Then I should see "Finish report" in the task list
    And I should see "Call mom" in the task list

  Scenario: Mark a task as done
    Given the application is started
    And I have a task "Learn BDD" with status "undone"
    When I mark task "Learn BDD" as "done"
    Then the task "Learn BDD" should be "done"

  Scenario: Mark a task as undone
    Given the application is started
    And I have a task "Write tests" with status "done"
    When I mark task "Write tests" as "undone"
    Then the task "Write tests" should be "undone"

  Scenario: Remove a task
    Given the application is started
    And I have a task "Old task" with status "undone"
    When I remove the task "Old task"
    Then I should not see "Old task" in the task list

  Scenario: Try to update a non-existent task
    Given the application is started
    When I try to mark a non-existent task with ID "99" as "done"
    Then I should see an error message "Task with ID 99 not found."

  Scenario: Try to remove a non-existent task
    Given the application is started
    When I try to remove a non-existent task with ID "99"
    Then I should see an error message "Task with ID 99 not found."
