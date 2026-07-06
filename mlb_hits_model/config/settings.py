import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATABASE_PATH = os.path.join(BASE_DIR, "mlb_hits.db")

LAST_SEASON = 2025
CURRENT_SEASON = 2026

MIN_GAMES_THRESHOLD = 10

ODDS_API_KEY = "0fd94043ec76812d6fd3f6b26d8a64a5"

DB_PATH = "mlb_hits.db"