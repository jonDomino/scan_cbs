"""
helpers/utils.py

Shared helpers:
  - HTTP fetching with simple retry
  - CBS-specific parsing helpers
"""

import re
import time
import random
import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0",
}


def fetch_html(url, timeout=10, retries=3, backoff_factor=0.5):
    """
    Fetch HTML with a few retries and basic backoff.
    Returns response.text or raises the last exception.
    """
    last_exc = None
    for attempt in range(retries):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            return resp.text
        except Exception as e:
            last_exc = e
            sleep_time = backoff_factor * (2 ** attempt) + random.random() * 0.1
            time.sleep(sleep_time)

    raise last_exc


def extract_cbs_team_id_from_logo_src(src):
    """
    From a CBS logo URL like:
        https://sports.cbsimg.net/fly/images/team-logos/21162.svg
        https://sports.cbsimg.net/fly/images/team-logos/alt/21129.svg
    extract "21162" or "21129" as a string.
    """
    if not src:
        return None
    m = re.search(r"/team-logos/(?:alt/)?(\d+)\.svg", src)
    return m.group(1) if m else None


def extract_game_code_from_url(url):
    """
    From:
      https://www.cbssports.com/college-basketball/gametracker/live/NCAAB_20251115_KENTST@CLEVST/
    return:
      NCAAB_20251115_KENTST@CLEVST
    """
    if not url:
        return None
    m = re.search(
        r"/college-basketball/gametracker/(?:live|boxscore|playbyplay|preview|recap|expert-picks)/([^/]+)/",
        url,
    )
    return m.group(1) if m else None
