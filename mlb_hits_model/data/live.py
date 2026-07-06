import requests

TEAM_IDS = {
    "ARI": 109, "ATL": 144, "BAL": 110, "BOS": 111, "CHC": 112,
    "CWS": 145, "CIN": 113, "CLE": 114, "COL": 115, "DET": 116,
    "HOU": 117, "KC": 118, "LAA": 108, "LAD": 119, "MIA": 146,
    "MIL": 158, "MIN": 142, "NYM": 121, "NYY": 147, "OAK": 133,
    "PHI": 143, "PIT": 134, "SD": 135, "SF": 137, "SEA": 136,
    "STL": 138, "TB": 139, "TEX": 140, "TOR": 141, "WSH": 120
}

def get_live_hits(team_abbr):
    team_id = TEAM_IDS.get(team_abbr.upper())
    if not team_id:
        return None

    url = f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&teamId={team_id}&gameType=R"
    resp = requests.get(url).json()

    today_pk = None
    for date in resp.get("dates", []):
        for game in date.get("games", []):
            status = game["status"]["statusCode"]
            if status in ["I", "F", "IR"]:
                today_pk = game["gamePk"]

    if not today_pk:
        return None

    box_url = f"https://statsapi.mlb.com/api/v1/game/{today_pk}/boxscore"
    box = requests.get(box_url).json()
    teams = box.get("teams", {})

    for side in ["home", "away"]:
        team_data = teams.get(side, {})
        tid = team_data.get("team", {}).get("id")
        if tid == team_id:
            hits = team_data.get("teamStats", {}).get("batting", {}).get("hits", None)
            return hits

    return None