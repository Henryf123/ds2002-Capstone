"""ACC Reality Check: read-only FastAPI service backed by acc.db."""
from contextlib import closing
from datetime import date
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Query

DB_PATH = Path(os.environ.get("ACC_DB_PATH", Path(__file__).with_name("acc.db"))).resolve()
app = FastAPI(title="ACC Reality Check", version="1.0.0")


def query(sql, params=()):
    if not DB_PATH.is_file():
        raise HTTPException(503, "Database unavailable; upload acc.db beside main.py.")
    try:
        with closing(sqlite3.connect(DB_PATH.as_uri() + "?mode=ro", uri=True)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(row) for row in conn.execute(sql, params).fetchall()]
    except sqlite3.Error as exc:
        raise HTTPException(503, "Database query unavailable; check the deployed schema.") from exc


SUMMARY_SQL = """
WITH latest AS (SELECT MAX(snapshot_date) AS d FROM ratings),
stats AS (
    SELECT tg.team_id, COUNT(*) AS games,
           SUM(tg.margin > 0) AS wins, SUM(tg.margin < 0) AS losses,
           AVG(r.barthag) AS avg_opp_barthag,
           COUNT(*) - COUNT(r.barthag) AS unrated_opponents
    FROM team_games tg
    JOIN teams opponent ON opponent.team_id = tg.opp_id
    LEFT JOIN ratings r ON r.team = opponent.torvik_name
        AND r.snapshot_date = (SELECT d FROM latest)
    GROUP BY tg.team_id
)
SELECT t.team_id, t.torvik_name AS team, t.espn_name,
       COALESCE(s.games, 0) AS games, COALESCE(s.wins, 0) AS wins,
       COALESCE(s.losses, 0) AS losses,
       COALESCE(s.wins, 0) || '-' || COALESCE(s.losses, 0) AS record,
       ROUND(1.0 * s.wins / NULLIF(s.games, 0), 4) AS win_pct,
       ROUND(r.adjoe - r.adjde, 3) AS efficiency_margin,
       ROUND(s.avg_opp_barthag, 4) AS avg_opp_barthag,
       COALESCE(s.unrated_opponents, 0) AS unrated_opponents,
       r.snapshot_date,
       CASE WHEN s.avg_opp_barthag IS NULL THEN 'Insufficient rated opponents'
            WHEN 1.0 * s.wins / NULLIF(s.games, 0) >= 0.75
                 AND s.avg_opp_barthag < 0.5 THEN 'Strong record / weaker opponents'
            WHEN s.avg_opp_barthag >= 0.5 THEN 'Above-average opponents'
            ELSE 'Below-average opponents' END AS label
FROM teams t
LEFT JOIN stats s ON s.team_id = t.team_id
LEFT JOIN ratings r ON r.team = t.torvik_name
    AND r.snapshot_date = (SELECT d FROM latest)
WHERE t.is_acc = 1
"""


@app.get("/")
def root():
    return {"service": "ACC Reality Check", "docs": "/docs", "data_source": "uploaded acc.db"}


@app.get("/teams")
def teams():
    """All ACC teams, ESPN records, latest ratings and schedule labels."""
    return query(SUMMARY_SQL + " ORDER BY efficiency_margin DESC, team")


@app.get("/teams/{team}")
def one_team(team: str):
    """Accept an ESPN or Torvik name, case-insensitively; unknown teams return 404."""
    rows = query(SUMMARY_SQL + " AND (lower(t.espn_name) = lower(?) OR lower(t.torvik_name) = lower(?))", (team, team))
    if not rows:
        raise HTTPException(404, "ACC team not found.")
    result = rows[0]
    result["last_five_games"] = query("""
        SELECT tg.game_id, tg.eastern_date, o.espn_name AS opponent,
               tg.points, tg.opp_points, tg.margin,
               CASE WHEN tg.neutral_site = 1 THEN 'neutral'
                    WHEN tg.is_home = 1 THEN 'home' ELSE 'away' END AS venue
        FROM team_games tg JOIN teams o ON o.team_id = tg.opp_id
        JOIN games g ON g.game_id = tg.game_id
        WHERE tg.team_id = ?
        ORDER BY tg.eastern_date DESC, g.start_time_utc DESC, tg.game_id DESC LIMIT 5
    """, (result["team_id"],))
    return result


@app.get("/games")
def games(date: date = Query(..., description="Game date in America/New_York, YYYY-MM-DD")):
    return query("""
        SELECT g.game_id, g.eastern_date, g.start_time_utc,
               h.espn_name AS home_team, a.espn_name AS away_team,
               g.home_score, g.away_score, g.neutral_site
        FROM games g JOIN teams h ON h.team_id = g.home_id
        JOIN teams a ON a.team_id = g.away_id
        WHERE g.eastern_date = ? ORDER BY g.start_time_utc, g.game_id
    """, (date.isoformat(),))


def current_rating(name):
    rows = query("""
        SELECT r.team, r.snapshot_date, r.adjoe, r.adjde, r.barthag,
               r.adjoe - r.adjde AS efficiency_margin
        FROM ratings r
        WHERE r.snapshot_date = (SELECT MAX(snapshot_date) FROM ratings)
          AND (lower(r.team) = lower(?) OR EXISTS (
              SELECT 1 FROM teams t WHERE t.torvik_name = r.team
              AND lower(t.espn_name) = lower(?)))
    """, (name, name))
    if not rows:
        raise HTTPException(404, "Team has no rating in the latest snapshot.")
    return rows[0]


@app.get("/matchup")
def matchup(a: str, b: str):
    ra, rb = current_rating(a), current_rating(b)
    if ra["team"] == rb["team"]:
        raise HTTPException(400, "Choose two different teams.")
    favorite = ra["team"] if ra["barthag"] > rb["barthag"] else rb["team"] if rb["barthag"] > ra["barthag"] else None
    return {"a": ra, "b": rb, "favorite": favorite,
            "efficiency_margin_gap_a_minus_b": round(ra["efficiency_margin"] - rb["efficiency_margin"], 3),
            "method": "Higher latest Barthag; tied ratings have no favorite; no venue adjustment."}


LEADER_STATS = {name: name for name in ("points", "rebounds", "assists", "steals", "blocks")}


@app.get("/leaders")
def leaders(stat: str = "points", limit: int = Query(20, ge=1, le=1000)):
    """Per-appearance averages, with games played; DNP entries are excluded upstream."""
    if stat not in LEADER_STATS:
        raise HTTPException(400, "stat must be points, rebounds, assists, steals, or blocks.")
    column = LEADER_STATS[stat]  # Identifier comes only from this fixed allowlist.
    sql = f"""
        SELECT p.player_id, MAX(p.player_name) AS player,
               t.torvik_name AS team, COUNT(*) AS games_played,
               SUM(p.{column}) AS total,
               ROUND(AVG(p.{column}), 3) AS per_game
        FROM player_games p JOIN teams t ON t.team_id = p.team_id
        WHERE t.is_acc = 1
        GROUP BY p.team_id, p.player_id, t.torvik_name
        ORDER BY AVG(p.{column}) DESC, p.player_id, p.team_id LIMIT ?
    """
    return {"stat": stat, "unit": "per recorded appearance", "players": query(sql, (limit,))}
