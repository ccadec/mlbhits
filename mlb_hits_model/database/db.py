import sqlite3
from config.settings import DATABASE_PATH

def init_db():
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS team_hits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team TEXT,
            season INTEGER,
            game_pk INTEGER UNIQUE,
            hits INTEGER
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team TEXT,
            game_date TEXT,
            projected_hits REAL,
            season_avg REAL,
            last_30_avg REAL,
            line REAL,
            over_odds INTEGER,
            under_odds INTEGER,
            fair_over_odds INTEGER,
            fair_under_odds INTEGER,
            edge_over REAL,
            edge_under REAL,
            flagged INTEGER
        )
    """)

    conn.commit()
    conn.close()
    print("Database initialized.")