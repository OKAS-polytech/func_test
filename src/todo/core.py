# src/todo/core.py
from typing import NamedTuple, List, Optional

# --- Data Structures ---

class Task(NamedTuple):
    id: int
    title: str
    is_done: bool

class AppState(NamedTuple):
    tasks: List[Task]
    next_id: int
    error_message: Optional[str] = None

# --- Initial State ---

def initial_state() -> AppState:
    """Returns the initial state of the application."""
    return AppState(tasks=[], next_id=1, error_message=None)

# --- Pure Functions (Functional Core) ---

def add_task(state: AppState, title: str) -> AppState:
    """Adds a new task to the state."""
    new_task = Task(id=state.next_id, title=title, is_done=False)
    return state._replace(
        tasks=state.tasks + [new_task],
        next_id=state.next_id + 1,
        error_message=None
    )

def update_task_status(state: AppState, task_id: int, is_done: bool) -> AppState:
    """Updates the status of a task."""
    task_found = False
    new_tasks = []
    for task in state.tasks:
        if task.id == task_id:
            task_found = True
            new_tasks.append(task._replace(is_done=is_done))
        else:
            new_tasks.append(task)

    if not task_found:
        return state._replace(error_message=f"Task with ID {task_id} not found.")

    return state._replace(tasks=new_tasks, error_message=None)

def remove_task(state: AppState, task_id: int) -> AppState:
    """Removes a task from the state."""
    task_to_remove = next((t for t in state.tasks if t.id == task_id), None)

    if task_to_remove is None:
        return state._replace(error_message=f"Task with ID {task_id} not found.")

    new_tasks = [t for t in state.tasks if t.id != task_id]
    return state._replace(tasks=new_tasks, error_message=None)

def format_task_list(state: AppState) -> str:
    """Formats the task list for display."""
    if not state.tasks:
        return "No tasks yet."

    lines = []
    for task in state.tasks:
        status_char = "X" if task.is_done else " "
        status_str = "完了" if task.is_done else "未完了"
        lines.append(f"[{status_char}] {task.id}: ({status_str}) {task.title}")

    return "\n".join(lines)
