import sqlite3

conn = sqlite3.connect("mlb_hits.db")
cursor = conn.cursor()

# The tables most likely to have historical hit data
tables_to_inspect = [
    "team_hits",
    "team_game_stats",
    "games",
    "projections"
]

for table in tables_to_inspect:
    print(f"\n{'='*50}")
    print(f"  TABLE: {table}")
    print(f"{'='*50}")

    # Show column names and types
    cursor.execute(f"PRAGMA table_info({table})")
    columns = cursor.fetchall()
    print("  Columns:")
    for col in columns:
        print(f"    - {col[1]} ({col[2]})")

    # Show first 3 rows as a sample
    cursor.execute(f"SELECT * FROM {table} LIMIT 3")
    rows = cursor.fetchall()
    print(f"  Sample rows ({len(rows)} shown):")
    for row in rows:
        print(f"    {row}")

conn.close()