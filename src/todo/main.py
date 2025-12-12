# src/todo/main.py
import json
from functools import wraps
from typing import Callable, TypeVar, Generic, Optional

from src.todo.core import AppState, initial_state, add_task, update_task_status, remove_task, format_task_list

# --- Configuration ---
DATA_FILE = "todo_data.json"

# --- Type Variables for IO Monad ---
A = TypeVar('A')
B = TypeVar('B')

# --- IO Monad Implementation ---
class IO(Generic[A]):
    """
    A simple IO Monad to encapsulate side effects.
    The 'effect' is a function that performs the side effect and returns a value.
    """
    def __init__(self, effect: Callable[[], A]):
        self.effect = effect

    def map(self, f: Callable[[A], B]) -> 'IO[B]':
        """Applies a pure function to the result of the IO operation."""
        return IO(lambda: f(self.effect()))

    def flat_map(self, f: Callable[[A], 'IO[B]']) -> 'IO[B]':
        """Chains another IO operation."""
        return IO(lambda: f(self.effect()).run())

    def run(self) -> A:
        """Executes the side effect."""
        return self.effect()

# --- IO Functions (Side Effects) ---

def read_file() -> IO[str]:
    def _effect():
        try:
            with open(DATA_FILE, 'r') as f:
                return f.read()
        except FileNotFoundError:
            return ""
    return IO(_effect)

def write_file(content: str) -> IO[None]:
    return IO(lambda: open(DATA_FILE, 'w').write(content))

def print_console(message: str) -> IO[None]:
    return IO(lambda: print(message))

def get_input() -> IO[str]:
    return IO(lambda: input("> "))

# --- State Persistence ---

def state_to_json(state: AppState) -> str:
    # NamedTuple needs to be converted to a dict for json serialization
    return json.dumps({
        "tasks": [dict(t._asdict()) for t in state.tasks],
        "next_id": state.next_id
    })

def json_to_state(json_str: str) -> AppState:
    if not json_str:
        return initial_state()
    try:
        data = json.loads(json_str)
        # Recreate Task NamedTuples from dicts
        tasks = [core.Task(**t) for t in data['tasks']]
        return AppState(tasks=tasks, next_id=data['next_id'])
    except (json.JSONDecodeError, TypeError):
        return initial_state()

# --- Command Parsing ---

def parse_command(state: AppState, command_str: str) -> AppState:
    """Parses user input and calls the appropriate core function."""
    parts = command_str.strip().split(maxsplit=1)
    command = parts[0]
    args = parts[1] if len(parts) > 1 else ""

    if command == "add" and args:
        return add_task(state, args)
    elif command == "done" and args.isdigit():
        return update_task_status(state, int(args), True)
    elif command == "undone" and args.isdigit():
        return update_task_status(state, int(args), False)
    elif command == "remove" and args.isdigit():
        return remove_task(state, int(args))
    elif command == "list":
        return state # No state change, just re-render
    else:
        return state._replace(error_message=f"Invalid command or arguments: '{command_str}'")

# --- Application Loop ---

def main_loop(state: AppState) -> IO[None]:
    """The main application loop, expressed as a chain of IO operations."""

    # 1. Format and display the current state
    output = format_task_list(state)
    if state.error_message:
        output += f"\nERROR: {state.error_message}"

    # 2. Chain IO operations: print -> get input
    program = print_console(f"--- TODO List ---\n{output}\n-------------------\nCommands: add, list, done, undone, remove, exit") \
        .flat_map(lambda _: get_input())

    # 3. Get user input and decide what to do next
    user_input = program.run()

    if user_input.lower() == 'exit':
        return print_console("Goodbye!") # End of recursion

    # 4. Parse command and compute new state (pure)
    new_state = parse_command(state, user_input)

    # 5. Save the new state to file (side effect)
    (write_file(state_to_json(new_state))).run()

    # 6. Recursively call the loop with the new state
    return main_loop(new_state)

def main():
    """Application entry point."""

    # Bootstrap the application: read state from file, then start the loop
    initial_io = read_file().map(json_to_state).flat_map(main_loop)

    # Run the entire program
    initial_io.run()

if __name__ == "__main__":
    main()
