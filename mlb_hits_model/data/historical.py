import requests
import sqlite3
from config.settings import DATABASE_PATH

TEAM_IDS = {
    "ARI": 109, "ATL": 144, "BAL": 110, "BOS": 111, "CHC": 112,
    "CWS": 145, "CIN": 113, "CLE": 114, "COL": 115, "DET": 116,
    "HOU": 117, "KC": 118, "LAA": 108, "LAD": 119, "MIA": 146,
    "MIL": 158, "MIN": 142, "NYM": 121, "NYY": 147, "OAK": 133,
    "PHI": 143, "PIT": 134, "SD": 135, "SF": 137, "SEA": 136,
    "STL": 138, "TB": 139, "TEX": 140, "TOR": 141, "WSH": 120
}

def fetch_team_hits(team_abbr, team_id, season):
    url = (
        f"https://statsapi.mlb.com/api/v1/schedule"
        f"?sportId=1&teamId={team_id}&season={season}"
        f"&gameType=R&fields=dates,games,gamePk,status,statusCode"
    )
    resp = requests.get(url)
    data = resp.json()

    game_pks = []
    for date in data.get("dates", []):
        for game in date.get("games", []):
            if game["status"]["statusCode"] == "F":
                game_pks.append(game["gamePk"])

    results = []
    for pk in game_pks:
        box_url = f"https://statsapi.mlb.com/api/v1/game/{pk}/boxscore"
        box = requests.get(box_url).json()
        teams = box.get("teams", {})
        for side in ["home", "away"]:
            team_data = teams.get(side, {})
            tid = team_data.get("team", {}).get("id")
            if tid == team_id:
                hits = team_data.get("teamStats", {}).get("batting", {}).get("hits", None)
                if hits is not None:
                    results.append({"game_pk": pk, "hits": hits})
    return results

def load_season(season):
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
    conn.commit()

    for abbr, team_id in TEAM_IDS.items():
        print(f"Fetching {abbr} {season}...")
        try:
            games = fetch_team_hits(abbr, team_id, season)
            for g in games:
                cursor.execute("""
                    INSERT OR IGNORE INTO team_hits (team, season, game_pk, hits)
                    VALUES (?, ?, ?, ?)
                """, (abbr, season, g["game_pk"], g["hits"]))
            conn.commit()
            print(f"  Stored {len(games)} games for {abbr} {season}")
        except Exception as e:
            print(f"  Error on {abbr} {season}: {e}")

    conn.close()
    print(f"\nSeason {season} load complete.")