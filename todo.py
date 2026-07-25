from db import get_connection
import psycopg2


def create_table():
    """
    Create the todos table if it doesn't already exist.
    """
    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS todos (
                        id SERIAL PRIMARY KEY,
                        task TEXT NOT NULL,
                        is_done BOOLEAN DEFAULT FALSE,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    )
                """)
    finally:
        if conn is not None:
            conn.close()


def add_task(task_text):
    """
    Insert a new task and return its generated id.
    Raises ValueError if task_text is empty/whitespace.
    """
    stripped = task_text.strip()
    if not stripped:
        raise ValueError("task cannot be empty")

    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO todos (task) VALUES (%s) RETURNING id",
                    (stripped,)
                )
                new_id = cur.fetchone()[0]
        return new_id
    finally:
        if conn is not None:
            conn.close()


def list_tasks(show_done=True):
    """
    Return all tasks as a list of dicts.
    If show_done is False, only unfinished tasks are returned.

    NOTE: uses fetchall(), loading the entire result set into memory.
    Fine at this table's scale; would need LIMIT/OFFSET pagination or a
    server-side cursor if this table ever grows very large.
    """
    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                if show_done:
                    cur.execute(
                        "SELECT id, task, is_done, created_at FROM todos ORDER BY id"
                    )
                else:
                    cur.execute(
                        "SELECT id, task, is_done, created_at FROM todos "
                        "WHERE is_done = FALSE ORDER BY id"
                    )
                rows = cur.fetchall()
                columns = [desc[0] for desc in cur.description]
        return [dict(zip(columns, row)) for row in rows]
    finally:
        if conn is not None:
            conn.close()


def update_task(task_id, new_text=None, is_done=None):
    """
    Partially update a task. Only fields that are not None get changed.
    Returns True if a row was updated, False if task_id didn't exist.
    Raises ValueError if new_text is provided but empty, or if nothing to update.
    """
    if new_text is not None:
        new_text = new_text.strip()
        if not new_text:
            raise ValueError("task text cannot be empty")

    if new_text is None and is_done is None:
        raise ValueError("nothing to update")

    # Column names below are fixed in code, never derived from user input.
    # Only the VALUES are parameterized via %s — this stays SQL-injection safe.
    set_clauses = []
    params = []
    if new_text is not None:
        set_clauses.append("task = %s")
        params.append(new_text)
    if is_done is not None:
        set_clauses.append("is_done = %s")
        params.append(is_done)

    params.append(task_id)
    # Defensive guard: this should be unreachable because of the ValueError
    # check above, but if this function is ever refactored and that check
    # gets moved/removed, this stops a malformed SQL string from ever
    # reaching the database instead of failing with a confusing DB error.
    if not set_clauses:
        raise ValueError("nothing to update")
    sql = f"UPDATE todos SET {', '.join(set_clauses)} WHERE id = %s"

    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                try:
                    cur.execute(sql, tuple(params))
                except psycopg2.Error as e:
                    raise ValueError(f"invalid update values: {e}")
                rowcount = cur.rowcount
        return rowcount > 0
    finally:
        if conn is not None:
            conn.close()


def delete_task(task_id):
    """
    Delete a task by id.
    Returns True if a row was deleted, False if task_id didn't exist.
    """
    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM todos WHERE id = %s", (task_id,))
                rowcount = cur.rowcount
        return rowcount > 0
    finally:
        if conn is not None:
            conn.close()


def _prompt_yes_no(prompt):
    """
    Ask a y/n question, re-prompting until a valid answer or blank is given.
    Returns True, False, or None (blank = no change).
    """
    while True:
        raw = input(prompt).strip().lower()
        if raw == "":
            return None
        if raw == "y":
            return True
        if raw == "n":
            return False
        print("Please enter y, n, or leave blank.")


def _prompt_task_id(prompt="Task ID: "):
    """
    Ask for a task id, re-prompting until a valid integer is given.
    """
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Please enter a numeric ID.")


def run_menu():
    """
    Run the interactive to-do list CLI loop.
    """
    create_table()

    while True:
        try:
            print("\n1) Add  2) List  3) Update  4) Delete  5) Exit")
            choice = input("Choose an option: ").strip()

            if choice == "1":
                text = input("Task: ")
                try:
                    new_id = add_task(text)
                    print(f"Added task #{new_id}")
                except ValueError as e:
                    print(e)

            elif choice == "2":
                rows = list_tasks()
                if not rows:
                    print("No tasks yet.")
                else:
                    for row in rows:
                        status = "done" if row["is_done"] else "pending"
                        print(f"#{row['id']} [{status}] {row['task']}")

            elif choice == "3":
                # NOTE: only the update_task() call below is wrapped in
                # try/except ValueError — the prompts above it self-validate
                # internally and cannot raise ValueError. Keep any future
                # risky code inside the try, not above it.
                task_id = _prompt_task_id()
                is_done_val = _prompt_yes_no("Mark as done? (y/n, blank = no change): ")
                new_text = input("New text (blank = no change): ").strip()
                new_text = new_text if new_text != "" else None
                try:
                    ok = update_task(task_id, new_text=new_text, is_done=is_done_val)
                    print("Updated." if ok else f"No task with id {task_id}.")
                except ValueError as e:
                    print(e)

            elif choice == "4":
                task_id = _prompt_task_id()
                ok = delete_task(task_id)
                print("Deleted." if ok else f"No task with id {task_id}.")

            elif choice == "5":
                break

            else:
                print("Invalid choice.")

        except ConnectionError as e:
            print(f"Database error: {e}")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break