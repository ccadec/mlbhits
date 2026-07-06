import unicodedata
from data.odds_fetcher import get_mlb_player_hit_props, get_remaining_api_calls
from data.lineup_fetcher import get_confirmed_lineup, get_game_pk_for_today
from models.lineup_odds import build_full_lineup_projection

# --- CONFIG ---
HOME_TEAM = "BOS"
AWAY_TEAM = "LAA"

# --- STEP 1: Pull player props ---
print(f"Fetching player props for {AWAY_TEAM} @ {HOME_TEAM}...")
props = get_mlb_player_hit_props(HOME_TEAM, AWAY_TEAM)

if not props:
    print("No props returned. Check team abbreviations or API key.")
    exit()

home_odds = props.get(HOME_TEAM, {})
away_odds = props.get(AWAY_TEAM, {})

print(f"Props found — {HOME_TEAM}: {len(home_odds)} players | "
      f"{AWAY_TEAM}: {len(away_odds)} players")

# --- STEP 2: Pull confirmed lineup ---
print(f"\nFetching confirmed lineup from MLB Stats API...")
game_pk = get_game_pk_for_today(HOME_TEAM, AWAY_TEAM)

if not game_pk:
    print("Could not find game_pk. Check team abbreviations or try again later.")
    exit()

print(f"Game PK found: {game_pk}")
lineup = get_confirmed_lineup(game_pk)

if not lineup:
    print("Lineup not confirmed yet. Try again closer to game time.")
    exit()

# Lineup is now keyed by team abbreviation — no home/away confusion
home_batting_order = lineup.get(HOME_TEAM, {}).get("batting_order", [])
away_batting_order = lineup.get(AWAY_TEAM, {}).get("batting_order", [])

if not home_batting_order or not away_batting_order:
    print(f"Could not find batting orders for {HOME_TEAM} and {AWAY_TEAM}.")
    print(f"Teams found in lineup: {list(lineup.keys())}")
    exit()

print(f"Lineup confirmed — "
      f"{HOME_TEAM}: {len(home_batting_order)} slots | "
      f"{AWAY_TEAM}: {len(away_batting_order)} slots")

# --- STEP 3: Run Option B for both teams ---
home_result = build_full_lineup_projection(HOME_TEAM, home_batting_order, home_odds)
away_result = build_full_lineup_projection(AWAY_TEAM, away_batting_order, away_odds)

# --- STEP 4: Side by side summary ---
print(f"\n{'='*55}")
print(f"  GAME SUMMARY — {AWAY_TEAM} @ {HOME_TEAM}")
print(f"{'='*55}")
print(f"  {'':30} {HOME_TEAM:>8} {AWAY_TEAM:>8}")
print(f"  {'-'*48}")
print(f"  {'Consensus projection':30} "
      f"{home_result['consensus_hits']:>8} "
      f"{away_result['consensus_hits']:>8}")
print(f"  {'Historical projection':30} "
      f"{str(home_result['db_projection']):>8} "
      f"{str(away_result['db_projection']):>8}")
print(f"  {'Final blended projection':30} "
      f"{home_result['final_projection']:>8} "
      f"{away_result['final_projection']:>8}")
print(f"  {'Recommended fair line':30} "
      f"{home_result['suggested_line']:>8} "
      f"{away_result['suggested_line']:>8}")
print(f"  {'Fair over odds':30} "
      f"{home_result['fair_over']:>+8} "
      f"{away_result['fair_over']:>+8}")
print(f"  {'Fair under odds':30} "
      f"{home_result['fair_under']:>+8} "
      f"{away_result['fair_under']:>+8}")
print(f"  {'Prop slots covered':30} "
      f"   {home_result['slots_with_props']}/9    "
      f"{away_result['slots_with_props']}/9")
print(f"{'='*55}")