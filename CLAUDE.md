# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Puck Projector (puckprojector.com) is a website that projects NHL players' stats across a full season.

The site is live at https://puckprojector.com. Update this file when decisions or structure change.

## Scope (first version)

- Stats: goals, assists and points.
- Players shown: the top 100 by current points, displayed in order of projected points (highest first).
  - Why choose by current points: choosing by projected points would let players with very few games jump to the top. For example, 3 points in 1 game projects to 252.
- Layout: one table on a single page, styled like a spreadsheet (Excel-style rows and columns), with a black background, white text in a typewriter-style (monospace) font, and a dark green fill (#0f2614) on the projected columns; the row under the mouse turns dark gold (#3d3500). Chosen in December 2026 after trying navy, grey and purple fills.
- Mobile: the row-number and Player Name columns are frozen (like Excel's Freeze Panes), so they stay in view when the table scrolls sideways. Screens under 600px wide get less padding and smaller text.
- Sharing: the page has a meta description, an SVG puck favicon (a data URL in the template) and Open Graph tags for link previews. There's no preview image yet, which would need a PNG.
- Player pages: each name in the table links to a bio page at `puckprojector.com/connormcdavid` (first and last name, lower case, no accents, spaces or punctuation; if two players in the top 100 share a name, the one with the higher player ID gets it added, e.g. `eliaspettersson-8483678`). It has a pixel-art portrait, team, number, position, shooting hand, birth date and place, height and weight, draft details ("Undrafted" if none), NHL regular-season stats by season (games played, goals, assists, points) with a career total, and NHL trophies.
  - Below the career total: projected career totals at 1,000, 1,250, 1,500 and 1,750 games (`MILESTONES` in `player_pages.py`), using `project()` with the milestone in place of 84; projected points = projected goals + projected assists. Milestones the player has already passed are left out. No 2,000 row: the NHL record is 1,779 games (Patrick Marleau). There's no written bio: no free source has records or personal stories, and hand-written ones would go stale as players enter the top 100.
  - Portrait: a pixel-art jersey seen from the back, in the team's colours, with the surname across the shoulders and the number below (chosen in December 2026 over the plain NHL headshot and a pixel-filtered headshot; the earlier sprite with facial hair and a Christmas hat was dropped). It's our own artwork, so it uses no NHL images. The script in `templates/player.html` draws it on a 64 × 64 canvas, shown at 192 × 192 with `image-rendering: pixelated`, on a pale ice-blue background, using a 3 × 5 pixel font (`FONT`). Accents are removed from surnames (Stützle → STUTZLE) and long surnames lose the gap between letters so they fit.
  - Colours: `TEAM_COLOURS` in `player_pages.py` gives (body, trim, letters) for each of the 32 team codes, roughly matching their home jerseys; edit it to tweak a team. The team is the profile's `currentTeamAbbrev`. A team missing from the list gets grey and white (`DEFAULT_COLOURS`). A test checks there are 32 teams.
- Form: compares today's table order with the previous *day's*, not the previous build's. The site builds several times a day but stats only change overnight, so comparing builds would show no movement after the first one. Each build publishes `site/rankings.json` (today's order, plus the previous day's order it compares with). The next build downloads it from https://puckprojector.com/rankings.json: on a new UK day, the old order becomes the comparison; on the same day, the comparison is kept. If the file can't be read, the Form column is empty and the build carries on. No database or commits needed.
- Sorting: the table starts in pPoints order. Clicking a column heading sorts by that column (numbers highest first, text A–Z), and clicking it again reverses the order. The row numbers stay 1–100.

### Table columns (in this order)

| Column | Contents |
|---|---|
| (no heading) | Row number, 1–100 |
| Player Name | First and last name |
| Form | A green ▲ or red ▼ if the player has moved 3 or more places (row number) since the previous day; otherwise blank. Players new to the top 100 are blank. Sorts by places moved. |
| Team | Team code, e.g. EDM. A player traded mid-season shows every team they've played for, joined with "/" (e.g. DET/MTL) in alphabetical order. |
| Games Played | From the API |
| Goals | From the API |
| Assists | From the API |
| Points | From the API |
| pGames | Games in a full season: always 84 |
| pGoals | Projected goals |
| pAssists | Projected assists |
| pPoints | Projected points: pGoals + pAssists (the column the table is sorted by at first) |

## Data source

Player stats come from the NHL API. This is an unofficial reference for it, written by the community: https://github.com/Zmalski/NHL-API-Reference

Look up endpoints and response formats there rather than guessing them.

Refresh the data once a day at 06:27 UK time (GMT in winter, BST in summer), with a backup refresh at 09:27.

### Endpoints (tested December 2026, 2026–27 season)

- **Use this one:** `https://api-web.nhle.com/v1/club-stats/{TEAM}/now`, e.g. `.../club-stats/EDM/now`. Its `skaters` array gives each player's `playerId`, `firstName.default`, `lastName.default`, `positionCode`, `gamesPlayed`, `goals`, `assists` and `points`. It covers one team per call, so fetch all 32 teams, combine the results, sort by points and keep the top 100.
- A player traded mid-season appears on more than one team, and each team only shows the stats they earned there. Add up a player's rows by `playerId` before sorting.
- **Player pages:** `https://api-web.nhle.com/v1/player/{playerId}/landing` gives `position`, `sweaterNumber`, `shootsCatches`, `birthDate`, `birthCity`, `heightInCentimeters` etc., `draftDetails` (missing for undrafted players), `headshot` (a 336 × 336 PNG with a see-through background), `seasonTotals` (every league and playoffs: keep `leagueAbbrev == "NHL"` and `gameTypeId == 2` for the NHL regular season; a traded season has one row per team, ordered by `sequence`), `careerTotals.regularSeason` and `awards`.
- `https://api-web.nhle.com/v1/skater-stats-leaders/current?categories=points&limit=100` returns the top scorers. It gives only one `value` per player (no games played, goals or assists), so it isn't enough on its own.
- `https://api.nhle.com/stats/rest/en/skater/summary` returned "Unsupported request" errors for every query we tried, so don't use it.

## Projection formula

Apply this formula to goals and assists:

```
projected = (stat / games played) × total games in season
```

- An NHL regular season is 84 games.
- Round the result to the nearest whole number, with exact halves rounding up (e.g. 20.5 → 21). Don't use Python's built-in `round()`, which rounds halves to the nearest even number (20.5 → 20).
- A player with 0 games played projects to 0, which avoids dividing by zero.
- Example: 40 points in 20 games → 40 / 20 = 2 → 2 × 84 = 168 projected points.
- **Projected points = projected goals + projected assists**, so the three projected columns always add up. This can differ by 1 from projecting points directly, because goals and assists are each rounded first (e.g. 1 goal and 1 assist in 8 games → 11 + 11 = 22, not 21).

Keep this calculation in a single function that can be tested, and have every page use it rather than repeating the maths.

## Tech stack

The site is static: no server and no database. Once a day, a Python script fetches the stats and fills them into a fixed HTML template, producing a finished `index.html`.

- **Python 3** (`python3` on WSL Ubuntu), using only the standard library (e.g. `urllib.request`, `json`, `unittest`). Ask before adding any packages.
- **Plain HTML + CSS** for the page, plus a small inline script in the template that sorts the table when a heading is clicked. Python still writes every row into the HTML, so the page still works without JavaScript (in pPoints order, just not sortable). No JavaScript libraries.
- **Hosting:** `.github/workflows/build-site.yml` runs the tests, builds the site and publishes `site/` to GitHub Pages. It runs daily at 06:27 and 09:27 UK time (the 09:27 run is a backup, because GitHub can start scheduled runs hours late or skip them; each is scheduled in both BST and GMT as UTC times, and a `check-time` job lets only the ones matching UK time build), on every push to `main`, and from the "Run workflow" button on the repository's Actions tab. The repository is public, and the repository's Pages source must be set to "GitHub Actions".
- **Domain:** https://puckprojector.com (registered with Namecheap until January 2028). Namecheap's DNS has 4 A records and 4 AAAA records for GitHub Pages, a `www` CNAME to `shaunlea.github.io.`, and a `_github-pages-challenge-shaunlea` TXT record that verifies the domain with GitHub. Keep the TXT record. The custom domain is set in the repository's Pages settings (no CNAME file is needed when deploying with Actions). Repository: github.com/shaunlea/puckprojector.
- GitHub turns off scheduled workflows in a public repository after 60 days with no new commits. If the daily update stops, re-enable it on the Actions tab.
- Pushing uses the owner's SSH key, which Claude's sandbox can't read. The owner runs `git push` themselves.

## Commands

- Run all tests: `python3 -m unittest`
- Run a single test: `python3 -m unittest test_projection.TestProject.test_example_from_spec`
- Fetch live stats and print the top 100 in the terminal: `python3 fetch_stats.py` (needs internet access; makes 33 API calls)
- Build the website: `python3 build_site.py` writes `site/index.html` and a page per player, e.g. `site/connormcdavid.html` (needs internet access; 133 API calls, about 40 seconds)
- View the built page: open `\\wsl.localhost\Ubuntu\home\shaun\code\puckprojector\site\index.html` in a Windows browser. This WSL has interop and automount turned off in `/etc/wsl.conf`, so commands like `explorer.exe` and `/mnt/c` paths don't work from WSL.

## Code layout

- `projection.py`: the projection formula (`project()`).
- `fetch_stats.py`: gets the team codes from `/v1/standings/now`, fetches each team's `club-stats`, merges traded players (`combine_players`), then picks the top 100 by points and orders them by projected points (`top_players`). Keep the network functions (`get_json`, `fetch_*`) separate from the logic functions, so the logic can be tested with fake rows and no internet.
- `templates/index.html`: the page layout, Excel-style CSS and the column-sorting script. Placeholders like `${rows}`, `${updated}` and `${season_games}` are filled in by Python's `string.Template`. In this file, a literal `$` must be written as `$$`.
- `form.py`: the Form logic (`next_rankings`, `places_moved`, `form_arrow`, and `FORM_PLACES` = 3). No network code.
- `player_pages.py`: turns a player's `landing` profile into a bio page (`render_player_page`) using `templates/player.html`. No network code, so it's tested with fake profiles.
- `templates/player.html`: the bio page layout, its own CSS (it doesn't share the main page's stylesheet, so change the font and table colours in both templates) and the pixel-portrait script.
- `build_site.py`: fetches the data (using `fetch_stats.py`), checks it looks sane (`check_players`: at least 100 players, not all on 0 points; otherwise it raises an error, the build fails and the live site keeps the previous page), turns each player into a table row (`render_row`, which HTML-escapes names), fills the template (`render_page`) and writes `site/index.html` and `site/rankings.json` (after downloading the live `rankings.json` with `fetch_live_rankings`), then fetches each player's profile (`fetch_player`) and writes their page to `site/{slug}.html` (`add_slugs` makes the slug from their name; links leave out `.html`, which GitHub Pages adds, and a small script puts it back when the page is opened from disk).
- `site/` is generated output and is git-ignored. Don't edit it by hand.
