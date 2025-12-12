# tests/step_defs/test_todo_app.py
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

from src.todo.core import (
    AppState,
    Task,
    initial_state,
    add_task,
    update_task_status,
    remove_task,
    format_task_list,
)

# --- Load Scenarios ---
scenarios('../features/todo_app.feature')

# --- Fixtures ---

@pytest.fixture
def context():
    """Holds the state of the application for a test scenario."""
    return {"state": initial_state()}

# --- Step Definitions ---

@given("the application is started")
def app_is_started(context):
    context["state"] = initial_state()

@given(parsers.parse('I have a task "{title}" with status "{status}"'))
def i_have_a_task(context, title, status):
    is_done = status == "done"
    task = Task(id=context["state"].next_id, title=title, is_done=is_done)
    new_tasks = context["state"].tasks + [task]
    context["state"] = context["state"]._replace(
        tasks=new_tasks,
        next_id=context["state"].next_id + 1
    )


# --- When Steps (Actions) ---

@when(parsers.parse('I add a task with title "{title}"'))
def add_new_task(context, title):
    context["state"] = add_task(context["state"], title)

@when("I list the tasks")
def list_tasks(context):
    context["output"] = format_task_list(context["state"])

@when(parsers.parse('I mark task "{title}" as "{status}"'))
def mark_task(context, title, status):
    task_id = next((t.id for t in context["state"].tasks if t.title == title), None)
    if task_id:
        is_done = status == "done"
        context["state"] = update_task_status(context["state"], task_id, is_done)

@when(parsers.parse('I remove the task "{title}"'))
def remove_a_task(context, title):
    task_id = next((t.id for t in context["state"].tasks if t.title == title), None)
    if task_id:
        context["state"] = remove_task(context["state"], task_id)

@when(parsers.parse('I try to mark a non-existent task with ID "{task_id}" as "{status}"'))
def mark_non_existent_task(context, task_id, status):
    is_done = status == "done"
    context["state"] = update_task_status(context["state"], int(task_id), is_done)

@when(parsers.parse('I try to remove a non-existent task with ID "{task_id}"'))
def remove_non_existent_task(context, task_id):
    context["state"] = remove_task(context["state"], int(task_id))


# --- Then Steps (Assertions) ---

@then(parsers.parse('I should see "{text}" in the task list'))
def i_should_see_in_list(context, text):
    output = format_task_list(context["state"])
    assert text in output

@then(parsers.parse('I should not see "{text}" in the task list'))
def i_should_not_see_in_list(context, text):
    output = format_task_list(context["state"])
    assert text not in output

@then(parsers.parse('the task "{title}" should be "{status}"'))
def task_should_have_status(context, title, status):
    is_done = status == "done"
    task = next((t for t in context["state"].tasks if t.title == title), None)
    assert task is not None
    assert task.is_done == is_done

@then(parsers.parse('I should see an error message "{message}"'))
def i_should_see_error(context, message):
    assert context["state"].error_message == message
