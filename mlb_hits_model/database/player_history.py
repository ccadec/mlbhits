import sqlite3
from config.settings import DB_PATH


def get_player_hit_probability(player_name):
    """
    Looks up a player's historical hit average from the database
    and converts it to a per-game hit probability (probability of
    getting at least 1 hit in a game).

    We use the team_hits table as a fallback for now.
    When player-level data is added later this will be the first
    place we look.

    Returns a float probability between 0 and 1.
    Returns the league average fallback if no data found.
    """
    # League average probability of a starter getting 1+ hit
    # Based on roughly 8.5 hits across 9 starters per game
    LEAGUE_AVG_PROB = 0.55

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # Check if we have a player-level table yet
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='player_hits'
        """)
        has_player_table = cursor.fetchone()

        if has_player_table:
            cursor.execute("""
                SELECT AVG(hits) FROM player_hits
                WHERE player_name = ? AND season = 2026
            """, (player_name,))
            avg = cursor.fetchone()[0]

            if avg is not None:
                # Convert average hits per game to probability of 1+ hit
                # Using Poisson approximation: P(X>=1) = 1 - e^(-lambda)
                import math
                prob = 1 - math.exp(-avg)
                conn.close()
                return round(prob, 4)

        conn.close()
        return LEAGUE_AVG_PROB

    except Exception as e:
        print(f"  Player history lookup error for {player_name}: {e}")
        return LEAGUE_AVG_PROB