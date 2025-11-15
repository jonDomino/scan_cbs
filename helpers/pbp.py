"""
helpers/pbp.py

Logic for scraping CBS play-by-play tables from a /gametracker/playbyplay/ page.

Exports:
  - scrape_cbs_pbp(url) -> list[dict]
"""

import re
from bs4 import BeautifulSoup
from .utils import fetch_html, extract_cbs_team_id_from_logo_src


def parse_clock_to_seconds(clock):
    """
    Convert a clock string like '18:22' to seconds remaining in the period.
    If unparsable, return None.
    """
    if not clock:
        return None
    m = re.match(r"(\d+):(\d+)", clock)
    if not m:
        return None
    minutes, seconds = map(int, m.groups())
    return minutes * 60 + seconds


def scrape_cbs_pbp(url):
    """
    Scrape CBS PBP table from a given playbyplay URL.

    Returns a list of dicts:
      {
        "period": int,
        "clock": "MM:SS",
        "clock_seconds_remaining": int or None,
        "team_id": str or None,
        "score_delta": str,
        "desc": str,
      }
    """
    html = fetch_html(url)
    soup = BeautifulSoup(html, "html.parser")

    # Find the main PBP table:
    # heuristic: table with lots of rows and multiple columns
    pbp_table = None
    for t in soup.find_all("table"):
        rows = t.find_all("tr")
        if len(rows) > 20:  # typical PBP tables are long
            pbp_table = t
            break

    if pbp_table is None:
        print("No PBP table found on page.")
        return []

    events = []
    current_period = 1

    for tr in pbp_table.find_all("tr"):
        tds = tr.find_all("td")
        # Expect at least [clock, team, score, desc]
        if len(tds) < 4:
            continue

        clock = tds[0].get_text(strip=True)
        team_td = tds[1]
        score_delta = tds[2].get_text(strip=True)
        desc = tds[3].get_text(" ", strip=True)

        # Period detection (very simple for 2 halves)
        # Adjust this if CBS uses different text for future periods.
        if "Start of 2nd half" in desc:
            current_period = 2

        # Extract team_id from logo in team_td (if present)
        team_id = None
        img = team_td.select_one("img")
        if img and img.has_attr("src"):
            team_id = extract_cbs_team_id_from_logo_src(img["src"])

        event = {
            "period": current_period,
            "clock": clock,
            "clock_seconds_remaining": parse_clock_to_seconds(clock),
            "team_id": team_id,
            "score_delta": score_delta,
            "desc": desc,
        }
        events.append(event)

    return events
