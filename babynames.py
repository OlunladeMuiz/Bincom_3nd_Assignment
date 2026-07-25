import re
import psycopg2
from psycopg2.extras import execute_values
from db import get_connection


def extract_names(html_path: str) -> dict[str, int]:
    """
    Extract (name, rank) pairs from the baby names HTML file.

    Each row in the table looks like:
        <tr align="right"><td>1</td><td>Jacob</td><td>Emma</td></tr>
    where the first <td> is the rank, the second is the male name,
    and the third is the female name for that rank.

    Returns a dict of {name: best_rank}. A name keeps its best
    (lowest) rank if it appears for both male and female.
    """
    row_pattern = re.compile(
        r"<tr align=\"right\"><td>(\d+)</td><td>([\w'-]+)</td><td>([\w'-]+)</td>"
    )

    try:
        with open(html_path, "r", encoding="utf-8") as f:
            html = f.read()
    except FileNotFoundError:
        raise FileNotFoundError(f"HTML file not found at: {html_path}")

    names: dict[str, int] = {}
    for match in row_pattern.finditer(html):
        rank = int(match.group(1))
        male_name = match.group(2)
        female_name = match.group(3)

        for name in (male_name, female_name):
            if name not in names or rank < names[name]:
                names[name] = rank

    if not names:
        print(f"Warning: no names extracted from {html_path} — check the HTML structure or regex pattern.")

    return names


def create_baby_names_table():
    """
    Create the baby_names table if it doesn't already exist.
    """
    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS baby_names (
                        id SERIAL PRIMARY KEY,
                        name TEXT NOT NULL UNIQUE,
                        rank INTEGER NOT NULL
                    )
                """)
    finally:
        if conn is not None:
            conn.close()


def save_names(names: dict[str, int]):
    """
    Bulk insert (name, rank) pairs into baby_names.
    Reruns safely: if a name already exists, its rank is updated only
    if the new rank is better (lower) than the stored one.
    """
    if not names:
        print("No names to save — skipping insert.")
        return

    rows = list(names.items())

    conn = None
    try:
        conn = get_connection()
        with conn:
            with conn.cursor() as cur:
                execute_values(
                    cur,
                    """
                    INSERT INTO baby_names (name, rank) VALUES %s
                    ON CONFLICT (name) DO UPDATE
                    SET rank = LEAST(baby_names.rank, EXCLUDED.rank)
                    """,
                    rows
                )
        print(f"Saved {len(rows)} names.")
    finally:
        if conn is not None:
            conn.close()