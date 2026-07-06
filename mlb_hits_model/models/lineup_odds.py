import sqlite3
import unicodedata
from config.settings import DB_PATH
from database.player_history import get_player_hit_probability


def implied_prob(american_odds):
    if american_odds < 0:
        return (-american_odds) / (-american_odds + 100)
    else:
        return 100 / (american_odds + 100)


def to_american_odds(prob):
    prob = max(0.01, min(0.99, prob))
    if prob >= 0.5:
        return round(-(prob / (1 - prob)) * 100)
    else:
        return round(((1 - prob) / prob) * 100)


def consensus_player_prob(book_odds_dict):
    """
    Takes a dictionary of {book_name: american_odds} for one player.
    Returns the average implied probability across all books.
    """
    probs = [implied_prob(odds) for odds in book_odds_dict.values()]
    return sum(probs) / len(probs)


def strip_accents(text):
    """
    Removes accented characters so that names like
    'Narvaez' and 'Narváez' match each other correctly.
    """
    return ''.join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    ).lower()


def get_historical_projection(team_abbr):
    """
    Pulls the historical hit averages from mlb_hits.db for a given team.
    Uses the team_hits table which contains per-game hit totals.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT AVG(hits) FROM team_hits
            WHERE team = ? AND season = 2025
        """, (team_abbr,))
        avg_2025 = cursor.fetchone()[0]

        cursor.execute("""
            SELECT AVG(hits) FROM team_hits
            WHERE team = ? AND season = 2026
        """, (team_abbr,))
        avg_2026 = cursor.fetchone()[0]

        cursor.execute("""
            SELECT AVG(hits) FROM (
                SELECT hits FROM team_hits
                WHERE team = ? AND season = 2026
                ORDER BY game_pk DESC
                LIMIT 30
            )
        """, (team_abbr,))
        avg_last30 = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*) FROM team_hits
            WHERE team = ? AND season = 2026
        """, (team_abbr,))
        games_2026 = cursor.fetchone()[0]

        conn.close()

        if avg_2025 is None and avg_2026 is None:
            return None

        avg_2025 = avg_2025 or avg_2026
        avg_2026 = avg_2026 or avg_2025
        avg_last30 = avg_last30 or avg_2026

        blended = (avg_last30 * 0.50) + (avg_2026 * 0.30) + (avg_2025 * 0.20)

        return {
            "avg_2025": round(avg_2025, 2),
            "avg_2026": round(avg_2026, 2),
            "avg_last30": round(avg_last30, 2),
            "blended": round(blended, 2),
            "games_2026": games_2026
        }

    except Exception as e:
        print(f"Database error for {team_abbr}: {e}")
        return None


def build_full_lineup_projection(team_abbr, batting_order, player_book_odds):
    """
    The Option B engine.

    batting_order: list of dicts from lineup_fetcher
        [{"name": "Jarren Duran", "position": "CF", "batting_slot": 1}, ...]

    player_book_odds: dict of {player_name: {book: odds}}
        from the odds API

    For each confirmed lineup slot:
    - If the player has props across 4+ books, use consensus probability
    - If the player has props across fewer books, use what we have
    - If the player has no props, use historical fallback probability

    Returns the full projection dict.
    """
    print(f"\n{'='*55}")
    print(f"  {team_abbr} — Full Lineup Projection (Option B)")
    print(f"{'='*55}")

    print(f"\n  CONFIRMED LINEUP vs MARKET PROPS")
    print(f"  {'-'*45}")

    total_expected = 0
    slots_with_props = 0
    slots_without_props = 0

    for player in batting_order:
        name = player["name"]
        slot = player["batting_slot"]
        position = player["position"]

        # Strip accents from this player's last name for matching
        clean_last = strip_accents(name.split()[-1])

        # Try to match this player to the odds API data
        # Uses accent-stripped last name so Narváez matches Narvaez
        matched_odds = None
        for odds_name, book_odds in player_book_odds.items():
            clean_odds_name = strip_accents(odds_name)
            if clean_last in clean_odds_name:
                matched_odds = book_odds
                break

        if matched_odds:
            prob = consensus_player_prob(matched_odds)
            source = f"consensus ({len(matched_odds)} books)"
            slots_with_props += 1
        else:
            prob = get_player_hit_probability(name)
            source = "historical fallback"
            slots_without_props += 1

        total_expected += prob
        print(f"  [{slot}] {name} ({position}): "
              f"{round(prob * 100, 1)}% — {source}")

    print(f"\n  Slots covered by props:    {slots_with_props}/9")
    print(f"  Slots using fallback:      {slots_without_props}/9")

    # --- CONSENSUS SUMMARY ---
    print(f"\n  LIVE CONSENSUS PROJECTION")
    print(f"  {'-'*45}")

    consensus_hits = round(total_expected, 2)
    suggested_line = round(total_expected * 2) / 2

    over_prob = 1 - (suggested_line - total_expected + 0.5)
    over_prob = max(0.45, min(0.55, over_prob))
    under_prob = 1 - over_prob

    fair_over = to_american_odds(over_prob)
    fair_under = to_american_odds(under_prob)

    print(f"  Expected hits:             {consensus_hits}")
    print(f"  Suggested fair line:       {suggested_line}")
    print(f"  Fair over odds:            {fair_over:+d}")
    print(f"  Fair under odds:           {fair_under:+d}")

    # --- HISTORICAL DATABASE ---
    print(f"\n  HISTORICAL DATABASE")
    print(f"  {'-'*45}")

    hist = get_historical_projection(team_abbr)

    if hist:
        print(f"  2025 season average:       {hist['avg_2025']} hits")
        print(f"  2026 season average:       {hist['avg_2026']} hits "
              f"({hist['games_2026']} games)")
        print(f"  Last 30 games average:     {hist['avg_last30']} hits")
        print(f"  Blended projection:        {hist['blended']} hits")
        db_projection = hist["blended"]
    else:
        print(f"  No historical data found for {team_abbr}")
        db_projection = None

    # --- COMBINED MODEL OUTPUT ---
    print(f"\n  COMBINED MODEL OUTPUT")
    print(f"  {'-'*45}")

    if db_projection:
        final_projection = round((consensus_hits + db_projection) / 2, 2)
        final_line = round(final_projection * 2) / 2

        print(f"  Live consensus projection: {consensus_hits} hits")
        print(f"  Historical projection:     {db_projection} hits")
        print(f"  Final blended projection:  {final_projection} hits")
        print(f"  Recommended fair line:     {final_line}")

        diff = round(final_projection - suggested_line, 2)
        if diff > 0.3:
            edge = "OVER leaning"
        elif diff < -0.3:
            edge = "UNDER leaning"
        else:
            edge = "NO CLEAR EDGE — line is fair"

        print(f"  Model lean:                {edge}")
    else:
        final_projection = consensus_hits
        final_line = suggested_line
        print(f"  Using consensus only:      {consensus_hits} hits")
        print(f"  Recommended fair line:     {suggested_line}")

    print(f"\n{'='*55}")

    return {
        "team": team_abbr,
        "consensus_hits": consensus_hits,
        "db_projection": db_projection,
        "final_projection": final_projection,
        "suggested_line": final_line,
        "fair_over": fair_over,
        "fair_under": fair_under,
        "slots_with_props": slots_with_props,
        "slots_without_props": slots_without_props
    }