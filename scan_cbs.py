"""
scan_cbs.py

Parallel CBS PBP collector:
1. Scrapes CBS scoreboard for all games.
2. Filters only games that have /gametracker/live/ links.
3. Converts them to play-by-play URLs.
4. Scrapes raw PBP rows via helpers/pbp.py.
5. Enriches rows using helpers/parsing.py.
6. Merges all games into one master DataFrame.

Output:
    cbs_live_pbp_master.csv
"""

import re
import pandas as pd
import concurrent.futures

# ------------------------------------------------------------
# Correct imports from helpers package
# ------------------------------------------------------------
from helpers.scoreboard import get_cbs_scoreboard
from helpers.pbp import scrape_cbs_pbp
from helpers.parsing import enrich_pbp_rows


# ------------------------------------------------------------
# Extract game_code from any CBS gametracker URL
# ------------------------------------------------------------
def extract_game_code(game_url: str):
    if not game_url:
        return None
    m = re.search(
        r"/college-basketball/gametracker/(?:live|boxscore|playbyplay|preview|recap|expert-picks)/([^/]+)/",
        game_url,
    )
    return m.group(1) if m else None


# ------------------------------------------------------------
# Filter scoreboard → only true live games with PBP availability
# ------------------------------------------------------------
def get_live_games():
    games = get_cbs_scoreboard()
    live = [
        g for g in games
        if g.get("game_url") and "/gametracker/live/" in g["game_url"]
    ]
    print(f"Found {len(live)} live games with CBS Gametracker /live/ pages.")
    return live


# ------------------------------------------------------------
# Worker: scrape + enrich a single game's PBP
# ------------------------------------------------------------
def scrape_one_game(game_dict):
    """
    Scrapes one CBS live game, enriches it, and returns list of dict rows.
    """

    game_url = game_dict["game_url"]
    game_code = extract_game_code(game_url)

    # Convert /live/ URL → /playbyplay/ URL
    pbp_url = game_url.replace("/gametracker/live/", "/gametracker/playbyplay/")

    print(f"[WORKER] Scraping {game_code} → {pbp_url}")

    try:
        # Step 1 — raw CBS PBP rows
        raw_events = scrape_cbs_pbp(pbp_url)
        print(f"[WORKER] {game_code}: {len(raw_events)} raw rows")
    except Exception as e:
        print(f"[ERROR] {game_code}: {e}")
        return []

    # Step 2 — enrichment layer
    enriched = enrich_pbp_rows(
        raw_events,
        home_team_id=game_dict.get("home_team_id"),
        away_team_id=game_dict.get("away_team_id"),
    )

    # Step 3 — package rows with metadata (excluding URLs now)
    final_rows = []
    for e in enriched:
        final_rows.append({
            "game_code": game_code,
            "status": game_dict.get("status"),
            "away_team_id": game_dict.get("away_team_id"),
            "home_team_id": game_dict.get("home_team_id"),
            "away_team_name": game_dict.get("away_team_name"),
            "home_team_name": game_dict.get("home_team_name"),
            **e   # append all enriched PBP fields
        })

    return final_rows


# ------------------------------------------------------------
# Orchestrator: parallel scrape of all CBS live games
# ------------------------------------------------------------
def build_cbs_live_pbp_master(workers=6):
    live_games = get_live_games()
    if not live_games:
        print("No live CBS games available.")
        return pd.DataFrame()

    all_rows = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(scrape_one_game, g) for g in live_games]

        for f in concurrent.futures.as_completed(futures):
            try:
                rows = f.result()
                all_rows.extend(rows)
            except Exception as e:
                print(f"[ERROR] Worker failed: {e}")

    if not all_rows:
        print("No enriched PBP rows extracted.")
        return pd.DataFrame()

    df = pd.DataFrame(all_rows)
    return df


# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
if __name__ == "__main__":
    df = build_cbs_live_pbp_master(workers=6)

    print(f"\nFinal master DataFrame shape: {df.shape}")

    if not df.empty:
        out = "cbs_live_pbp_master.csv"
        df.to_csv(out, index=False)
        print(f"Saved: {out}\n")

        print("Sample rows:")
        print(df.head(25))
