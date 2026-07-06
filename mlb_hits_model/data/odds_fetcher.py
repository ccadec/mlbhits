import requests
from config.settings import ODDS_API_KEY

BASE_URL = "https://api.the-odds-api.com/v4"

# Maps full API team names to short identifiers
TEAM_NAME_MAP = {
    "boston red sox": "BOS",
    "los angeles angels": "LAA",
    "new york yankees": "NYY",
    "new york mets": "NYM",
    "los angeles dodgers": "LAD",
    "san diego padres": "SD",
    "houston astros": "HOU",
    "atlanta braves": "ATL",
    "philadelphia phillies": "PHI",
    "kansas city royals": "KC",
    "tampa bay rays": "TB",
    "washington nationals": "WSH",
    "st. louis cardinals": "STL",
    "milwaukee brewers": "MIL",
    "san francisco giants": "SF",
    "toronto blue jays": "TOR",
    "arizona diamondbacks": "ARI",
    "colorado rockies": "COL",
    "chicago cubs": "CHC",
    "chicago white sox": "CWS",
    "cleveland guardians": "CLE",
    "detroit tigers": "DET",
    "minnesota twins": "MIN",
    "oakland athletics": "OAK",
    "seattle mariners": "SEA",
    "texas rangers": "TEX",
    "baltimore orioles": "BAL",
    "miami marlins": "MIA",
    "pittsburgh pirates": "PIT",
    "cincinnati reds": "CIN"
}

# Known rosters to sort players into correct teams
# We will build this dynamically but seed it with tonight's players
KNOWN_ROSTERS = {
    "BOS": [
        "jarren duran", "masataka yoshida", "ceddanne rafaela",
        "wilyer abreu", "vaughn grissom", "caleb durbin",
        "carlos narvaez", "josh lowe", "willson contreras"
    ],
    "LAA": [
        "logan o'hoppe", "jo adell", "jose siri",
        "anthony seigler", "tsung-che cheng", "zach neto",
        "denzer guzman", "jorge soler", "oswald peraza"
    ]
}

def get_team_for_player(player_name):
    """
    Looks up which team a player belongs to using our roster map.
    Returns the team abbreviation or 'unknown' if not found.
    """
    name_lower = player_name.lower()
    for team, roster in KNOWN_ROSTERS.items():
        if name_lower in roster:
            return team
    return "unknown"

def get_mlb_player_hit_props(home_team, away_team):
    """
    Pulls player hit props from all available books for a given matchup.
    Returns a dictionary organized by team and then by player.
    """

    # Step 1 - Get the list of live MLB events
    events_url = f"{BASE_URL}/sports/baseball_mlb/events"
    events_resp = requests.get(events_url, params={"apiKey": ODDS_API_KEY})

    if events_resp.status_code != 200:
        print(f"Error fetching events: {events_resp.status_code}")
        return None

    events = events_resp.json()

    # Step 2 - Find tonight's game
    target_event = None
    for event in events:
        h = event["home_team"].lower()
        a = event["away_team"].lower()
        home_search = home_team.lower()
        away_search = away_team.lower()
        if (home_search in h or home_search in a or
                away_search in h or away_search in a):
            target_event = event
            break

    if not target_event:
        print(f"Could not find a game matching {home_team} vs {away_team} tonight.")
        return None

    event_id = target_event["id"]
    full_home = target_event["home_team"]
    full_away = target_event["away_team"]
    print(f"Found game: {full_away} vs {full_home}")

    # Step 3 - Pull player hit props
    props_url = f"{BASE_URL}/sports/baseball_mlb/events/{event_id}/odds"
    props_resp = requests.get(props_url, params={
        "apiKey": ODDS_API_KEY,
        "regions": "us",
        "markets": "batter_hits",
        "oddsFormat": "american"
    })

    if props_resp.status_code != 200:
        print(f"Error fetching props: {props_resp.status_code}")
        return None

    data = props_resp.json()

    # Step 4 - Organize results by team and player
    team_props = {}

    for bookmaker in data.get("bookmakers", []):
        book_name = bookmaker["key"]
        for market in bookmaker.get("markets", []):
            if market["key"] != "batter_hits":
                continue
            for outcome in market.get("outcomes", []):
                player = outcome["description"]
                price = outcome["price"]

                # Sort player into correct team
                team = get_team_for_player(player)

                if team not in team_props:
                    team_props[team] = {}
                if player not in team_props[team]:
                    team_props[team][player] = {}

                team_props[team][player][book_name] = price

    return team_props


def get_remaining_api_calls():
    """
    Shows how many API calls you have left this month.
    """
    events_url = f"{BASE_URL}/sports/baseball_mlb/events"
    resp = requests.get(events_url, params={"apiKey": ODDS_API_KEY})
    remaining = resp.headers.get("x-requests-remaining", "unknown")
    used = resp.headers.get("x-requests-used", "unknown")
    print(f"API calls used: {used} | Remaining: {remaining}")