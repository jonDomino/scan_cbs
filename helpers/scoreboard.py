"""
helpers/scoreboard.py

Logic for scraping the CBS college basketball scoreboard.

Exports:
  - get_cbs_scoreboard() -> list[dict]
"""

from bs4 import BeautifulSoup
from .utils import fetch_html, extract_cbs_team_id_from_logo_src

SCOREBOARD_URL = "https://www.cbssports.com/college-basketball/scoreboard/"
CBS_BASE = "https://www.cbssports.com"


def _parse_team_td(td):
    """
    Given a scoreboard team <td>, return (team_id, team_name).
    """
    img = td.select_one("img")
    team_id = extract_cbs_team_id_from_logo_src(img["src"]) if img and img.has_attr("src") else None

    name_el = td.select_one(".team-name-link")
    team_name = name_el.get_text(strip=True) if name_el else None

    return team_id, team_name


def _parse_status(card):
    """
    Extract status text from a single-score-card element.
    Example: '2nd 9:05', 'Halftime', 'final', etc.
    """
    # In-game status usually looks like: <div class="game-status"><div class="game-status emphasis">2nd 9:05</div></div>
    status_el = card.select_one(".game-status .emphasis") or card.select_one(".game-status.emphasis")
    if status_el:
        return status_el.get_text(strip=True)

    # For preview / final cards, there might be a different layout.
    # Fallback to any game-status text.
    status_generic = card.select_one(".game-status")
    if status_generic:
        return status_generic.get_text(strip=True)

    return None


def _parse_game_url(card):
    """
    Extract the main gametracker link (live/boxscore/preview/recap) if present.
    """
    link = card.select_one('a[href*="/college-basketball/gametracker/"]')
    if not link or not link.has_attr("href"):
        return None
    href = link["href"]
    if href.startswith("http"):
        return href
    return CBS_BASE + href


def get_cbs_scoreboard(scoreboard_url: str = SCOREBOARD_URL):
    """
    Scrape the CBS scoreboard and return a list of dicts:

    {
        "game_url": full gametracker URL or None,
        "away_team_id": str or None,
        "home_team_id": str or None,
        "away_team_name": str or None,
        "home_team_name": str or None,
        "status": str or None
    }
    """
    print(f"Fetching scoreboard: {scoreboard_url}")
    html = fetch_html(scoreboard_url)
    soup = BeautifulSoup(html, "html.parser")

    cards = soup.select("div.single-score-card.collegebasketball")
    print(f"Found {len(cards)} raw cards on page.")

    games = []

    for card in cards:
        # Game URL (may be live, boxscore, preview, etc.)
        game_url = _parse_game_url(card)

        # Team rows inside the mini score table
        team_tds = card.select("td.team.team--collegebasketball")
        if len(team_tds) < 2:
            # If we cannot parse both teams, skip
            away_team_id = away_team_name = home_team_id = home_team_name = None
        else:
            away_team_id, away_team_name = _parse_team_td(team_tds[0])
            home_team_id, home_team_name = _parse_team_td(team_tds[1])

        status = _parse_status(card)

        games.append(
            {
                "game_url": game_url,
                "away_team_id": away_team_id,
                "home_team_id": home_team_id,
                "away_team_name": away_team_name,
                "home_team_name": home_team_name,
                "status": status,
            }
        )

    print(f"Extracted {len(games)} games from CBS scoreboard.")
    return games
