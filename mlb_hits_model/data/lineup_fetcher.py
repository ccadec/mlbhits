import requests


def get_confirmed_lineup(game_pk):
    """
    Pulls the confirmed starting lineup for both teams
    from the MLB Stats API for a given game_pk.

    Returns a dict keyed by TEAM ABBREVIATION:
    {
        "BOS": {
            "team_abbr": "BOS",
            "side": "away",
            "team_id": 111,
            "batting_order": [
                {"name": "Jarren Duran", "position": "CF", "batting_slot": 1},
                ...
            ]
        },
        "LAA": { ... }
    }
    Returns None if lineup is not confirmed yet.
    """
    url = f"https://statsapi.mlb.com/api/v1.1/game/{game_pk}/feed/live"

    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        game_data = data.get("gameData", {})
        live_data = data.get("liveData", {})
        boxscore = live_data.get("boxscore", {})
        teams = boxscore.get("teams", {})

        result = {}

        for side in ["home", "away"]:
            team_data = teams.get(side, {})
            team_info = game_data.get("teams", {}).get(side, {})
            team_abbr = team_info.get("abbreviation", "UNK")
            team_id = team_info.get("id")

            batting_order = []
            players = team_data.get("players", {})

            for player_id, player_info in players.items():
                slot = player_info.get("battingOrder")
                if slot is None:
                    continue

                batting_slot = int(slot) // 100
                full_name = player_info.get("person", {}).get("fullName", "Unknown")
                position = player_info.get("position", {}).get("abbreviation", "UNK")

                # parentTeamId is the player's actual team ID from the boxscore
                # This is what we confirmed from inspecting the raw API response
                parent_team_id = player_info.get("parentTeamId")

                # Filter out players who do not belong to this team
                # If parentTeamId is missing, include anyway
                if parent_team_id is not None and parent_team_id != team_id:
                    print(f"  Skipping {full_name} — listed under {team_abbr} "
                          f"but belongs to team ID {parent_team_id}")
                    continue

                batting_order.append({
                    "name": full_name,
                    "position": position,
                    "batting_slot": batting_slot
                })

            batting_order.sort(key=lambda x: x["batting_slot"])

            result[team_abbr] = {
                "team_abbr": team_abbr,
                "side": side,
                "team_id": team_id,
                "batting_order": batting_order
            }

        if not result:
            print("  Lineup not confirmed yet for this game.")
            return None

        confirmed_teams = [t for t, v in result.items() if v["batting_order"]]
        if not confirmed_teams:
            print("  Lineup not confirmed yet for this game.")
            return None

        print(f"  Lineup confirmed for: {', '.join(confirmed_teams)}")
        return result

    except Exception as e:
        print(f"  Error fetching lineup for game {game_pk}: {e}")
        return None


def get_game_pk_for_today(home_team_abbr, away_team_abbr):
    """
    Finds today's game_pk for a matchup using the MLB schedule API.
    Flexible matching handles abbreviation differences and home/away order.
    """
    from datetime import date
    today = date.today().strftime("%Y-%m-%d")

    url = (
        f"https://statsapi.mlb.com/api/v1/schedule"
        f"?sportId=1&date={today}&hydrate=team"
    )

    try:
        response = requests.get(url, timeout=10)
        data = response.json()

        dates = data.get("dates", [])
        if not dates:
            print(f"  No games found for {today}")
            return None

        # dates is a LIST — index into [0] to get the first date entry
        games = dates[0].get("games", [])
        if not games:
            print(f"  No games on MLB schedule for {today}")
            return None

        print(f"  Games on schedule today:")
        for game in games:
            h = game.get("teams", {}).get("home", {}).get("team", {}) \
                    .get("abbreviation", "?")
            a = game.get("teams", {}).get("away", {}).get("team", {}) \
                    .get("abbreviation", "?")
            pk = game.get("gamePk", "?")
            print(f"    {a} @ {h} | pk: {pk}")

        # First try: exact match on abbreviations and correct order
        for game in games:
            home_abbrev = game.get("teams", {}).get("home", {}) \
                              .get("team", {}).get("abbreviation", "")
            away_abbrev = game.get("teams", {}).get("away", {}) \
                              .get("team", {}).get("abbreviation", "")

            if home_abbrev == home_team_abbr and away_abbrev == away_team_abbr:
                print(f"  Matched: {away_abbrev} @ {home_abbrev}")
                return game.get("gamePk")

        # Second try: flexible match regardless of home/away order
        for game in games:
            home_abbrev = game.get("teams", {}).get("home", {}) \
                              .get("team", {}).get("abbreviation", "")
            away_abbrev = game.get("teams", {}).get("away", {}) \
                              .get("team", {}).get("abbreviation", "")

            abbrevs = {home_abbrev, away_abbrev}
            if home_team_abbr in abbrevs and away_team_abbr in abbrevs:
                print(f"  Matched (flexible): {away_abbrev} @ {home_abbrev}")
                return game.get("gamePk")

        # Third try: match by full team name
        team_url = "https://statsapi.mlb.com/api/v1/teams?sportId=1"
        team_response = requests.get(team_url, timeout=10)
        team_data = team_response.json()

        name_map = {}
        for team_info in team_data.get("teams", []):
            abbr = team_info.get("abbreviation", "")
            name = team_info.get("name", "")
            if abbr:
                name_map[abbr] = name

        home_team_name = name_map.get(home_team_abbr, "")
        away_team_name = name_map.get(away_team_abbr, "")

        for game in games:
            home_name = game.get("teams", {}).get("home", {}) \
                            .get("team", {}).get("name", "")
            away_name = game.get("teams", {}).get("away", {}) \
                            .get("team", {}).get("name", "")

            names = {home_name, away_name}
            if home_team_name in names and away_team_name in names:
                print(f"  Matched by name: {away_name} @ {home_name}")
                return game.get("gamePk")

        print(f"  No game found matching {away_team_abbr} vs {home_team_abbr}.")
        return None

    except Exception as e:
        print(f"  Error fetching schedule: {e}")
        return None