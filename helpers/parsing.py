"""
parsing.py
CBS → ESPN-style parsing utilities.

Takes raw CBS PBP rows and returns enriched rows with:
- points
- scoring_play
- shooting_play
- shot_value
- action_type
- is_deadball
- is_rebound
- rebound_type
- foul_type
- turnover_type
- event_id (sequence index)
"""

import re


# ---------------------------------------------------------
# Basic helpers
# ---------------------------------------------------------

def clean_points(score_delta: str):
    if not isinstance(score_delta, str):
        return 0
    if not score_delta.startswith("+"):
        return 0
    try:
        return int(score_delta.replace("+", "").strip())
    except:
        return 0


def classify_action(desc: str) -> str:
    d = desc.lower()

    # Shots
    if "three point" in d and "makes" in d:
        return "three_point_made"
    if "three point" in d and "misses" in d:
        return "three_point_missed"
    if "free throw" in d and "makes" in d:
        return "free_throw_made"
    if "free throw" in d and "misses" in d:
        return "free_throw_missed"
    if "makes" in d:
        return "two_point_made"
    if "misses" in d:
        return "two_point_missed"

    # Rebounds
    if "offensive rebound" in d:
        return "offensive_rebound"
    if "defensive rebound" in d:
        return "defensive_rebound"
    if "rebound" in d:
        return "rebound"

    # Fouls
    if "shooting foul" in d:
        return "shooting_foul"
    if "personal foul" in d:
        return "personal_foul"
    if "offensive foul" in d:
        return "offensive_foul"
    if "technical foul" in d:
        return "technical_foul"
    if "foul" in d:
        return "foul"

    # Turnovers
    if "turnover" in d:
        return "turnover"

    # Steals
    if "steal" in d:
        return "steal"

    # Blocks
    if "blocks" in d:
        return "block"

    # Timeouts
    if "timeout" in d:
        return "timeout"

    # Period edges
    if "start of" in d:
        return "start_period"
    if "end of period" in d:
        return "end_period"

    return "other"


def derive_shot_value(action_type):
    if "three_point" in action_type:
        return 3
    if "free_throw" in action_type:
        return 1
    if "two_point" in action_type:
        return 2
    return None


def classify_deadball(action_type):
    return action_type in {
        "timeout",
        "foul",
        "shooting_foul",
        "personal_foul",
        "offensive_foul",
        "technical_foul",
        "end_period",
    }


def classify_rebound_type(desc):
    d = desc.lower()
    if "offensive rebound" in d:
        return "offensive"
    if "defensive rebound" in d:
        return "defensive"
    if "rebound" in d:
        return "unknown"
    return None


def classify_turnover_type(desc):
    d = desc.lower()
    if "turnover" not in d:
        return None
    if "(" in d:
        return d.split("(")[-1].replace(")", "").strip()
    return "turnover"


# ---------------------------------------------------------
# Main Enrichment Function
# ---------------------------------------------------------

def enrich_pbp_rows(rows, home_team_id=None, away_team_id=None):
    """
    Take raw CBS rows (output of get_pbp) and add derived fields.
    Returns a NEW list of enriched dictionaries.

    Each enriched row includes:
    - everything original from CBS
    - all derived ESPN-like fields
    """

    enriched = []
    home_score = 0
    away_score = 0

    for idx, r in enumerate(rows):

        pts = clean_points(r.get("score_delta"))
        team_id = r.get("team_id")

        # Score accumulation
        if pts > 0 and team_id:
            if team_id == str(home_team_id):
                home_score += pts
            elif team_id == str(away_team_id):
                away_score += pts

        action_type = classify_action(r["desc"])
        shot_value = derive_shot_value(action_type)

        enriched.append({
            **r,
            "event_id": idx,
            "points": pts,
            "scoring_play": pts > 0,
            "shooting_play": ("makes" in r["desc"].lower() or "misses" in r["desc"].lower()),
            "shot_value": shot_value,
            "action_type": action_type,
            "is_deadball": classify_deadball(action_type),
            "is_rebound": "rebound" in r["desc"].lower(),
            "rebound_type": classify_rebound_type(r["desc"]),
            "foul_type": "foul" if "foul" in r["desc"].lower() else None,
            "turnover_type": classify_turnover_type(r["desc"]),
            "away_score": away_score,
            "home_score": home_score,
        })

    return enriched
