import sqlite3
from config.settings import DATABASE_PATH, LAST_SEASON, CURRENT_SEASON, MIN_GAMES_THRESHOLD
from models.fair_odds import implied_prob, to_american_odds

def get_team_avg(cursor, team, season):
    cursor.execute("""
        SELECT AVG(hits) FROM team_hits
        WHERE team = ? AND season = ?
    """, (team, season))
    result = cursor.fetchone()[0]
    return round(result, 2) if result else None

def get_last_n_avg(cursor, team, season, n=30):
    cursor.execute("""
        SELECT hits FROM team_hits
        WHERE team = ? AND season = ?
        ORDER BY game_pk DESC
        LIMIT ?
    """, (team, season, n))
    rows = cursor.fetchall()
    if not rows:
        return None
    avg = sum(r[0] for r in rows) / len(rows)
    return round(avg, 2)

def pregame_projection(team, line, over_odds, under_odds):
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    last_season_avg = get_team_avg(cursor, team, LAST_SEASON)
    current_season_avg = get_team_avg(cursor, team, CURRENT_SEASON)
    last_30_avg = get_last_n_avg(cursor, team, CURRENT_SEASON, 30)

    conn.close()

    if current_season_avg and last_30_avg:
        projected = round((current_season_avg * 0.4) + (last_30_avg * 0.4) + ((last_season_avg or current_season_avg) * 0.2), 2)
    elif current_season_avg:
        projected = round((current_season_avg * 0.6) + ((last_season_avg or current_season_avg) * 0.4), 2)
    else:
        projected = last_season_avg

    if not projected:
        return {"error": f"No data found for {team}"}

    book_over_prob = implied_prob(over_odds)
    book_under_prob = implied_prob(under_odds)

    model_over_prob = 1 - (line / (projected * 2)) if projected > 0 else 0.5
    model_over_prob = max(0.01, min(0.99, model_over_prob))
    model_under_prob = 1 - model_over_prob

    fair_over = to_american_odds(model_over_prob)
    fair_under = to_american_odds(model_under_prob)

    edge_over = round(model_over_prob - book_over_prob, 4)
    edge_under = round(model_under_prob - book_under_prob, 4)

    return {
        "team": team,
        "last_season_avg": last_season_avg,
        "current_season_avg": current_season_avg,
        "last_30_avg": last_30_avg,
        "projected_hits": projected,
        "line": line,
        "fair_over_odds": fair_over,
        "fair_under_odds": fair_under,
        "edge_over": edge_over,
        "edge_under": edge_under,
        "has_edge_over": edge_over > 0.03,
        "has_edge_under": edge_under > 0.03,
        "flagged": edge_over > 0.03 or edge_under > 0.03
    }