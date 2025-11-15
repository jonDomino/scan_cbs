"""
helpers/scoring.py

Cumulative scoring logic for CBS PBP rows.

Exports:
  - add_cumulative_scores(df) -> df with away_score_cum, home_score_cum
"""

import pandas as pd


def add_cumulative_scores(df: pd.DataFrame) -> pd.DataFrame:
    """
    Reconstruct cumulative away/home scores for each PBP row.

    Assumes df has columns:
        - game_code
        - away_team_id
        - home_team_id
        - team_id
        - score_delta
        - period
        - clock_seconds_remaining

    Returns df with:
        - away_score_cum
        - home_score_cum
    """
    if df.empty:
        df["away_score_cum"] = []
        df["home_score_cum"] = []
        return df

    # Sort chronologically: by game, period asc, clock remaining desc (20:00 -> 0:00)
    df = df.sort_values(
        ["game_code", "period", "clock_seconds_remaining"],
        ascending=[True, True, False],
    ).copy()

    df["away_score_cum"] = 0
    df["home_score_cum"] = 0

    # Group by game, then walk rows in time order
    for game_code, gdf in df.groupby("game_code", sort=False):
        # We expect away_team_id and home_team_id to be constant within a game
        away = str(gdf["away_team_id"].iloc[0])
        home = str(gdf["home_team_id"].iloc[0])

        away_score = 0
        home_score = 0

        for idx, row in gdf.iterrows():
            delta_raw = row.get("score_delta")
            delta = 0
            if isinstance(delta_raw, str) and delta_raw.startswith("+"):
                try:
                    delta = int(delta_raw.replace("+", "").strip())
                except ValueError:
                    delta = 0

            team = row.get("team_id")
            if delta > 0 and team is not None:
                if str(team) == away:
                    away_score += delta
                elif str(team) == home:
                    home_score += delta

            df.at[idx, "away_score_cum"] = away_score
            df.at[idx, "home_score_cum"] = home_score

    return df
