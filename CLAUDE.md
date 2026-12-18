# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Puck Projector (puckprojector.com) is a website that projects NHL players' stats across a full season.

The project is at the planning stage: no code has been written yet. Update this file as the tech stack, commands and structure are decided.

## Scope (first version)

- Stats: goals, assists and points.
- Players shown: the top 100 by current points, displayed in order of projected points (highest first).
  - Why choose by current points: choosing by projected points would let players with very few games jump to the top. For example, 3 points in 1 game projects to 246.
  - This is Claude's reading of the request, and the owner hasn't confirmed it yet.
- Layout: one table on a single page, styled like a spreadsheet (Excel-style rows and columns).

### Table columns (in this order)

| Column | Contents |
|---|---|
| Player name | First and last name |
| Team | Team code, e.g. EDM |
| Games Played | From the API |
| Goals | From the API |
| Assists | From the API |
| Points | From the API |
| pGames (82) | Games in a full season: always 82 |
| pGoals | Projected goals |
| pAssists | Projected assists |
| pPoints | Projected points (the column the table is sorted by) |

## Data source

Player stats come from the NHL API. This is an unofficial reference for it, written by the community: https://github.com/Zmalski/NHL-API-Reference

Look up endpoints and response formats there rather than guessing them.

Refresh the data once a day at 06:00 GMT.

### Endpoints (tested December 2026, 2026–27 season)

- **Use this one:** `https://api-web.nhle.com/v1/club-stats/{TEAM}/now`, e.g. `.../club-stats/EDM/now`. Its `skaters` array gives each player's `playerId`, `firstName.default`, `lastName.default`, `positionCode`, `gamesPlayed`, `goals`, `assists` and `points`. It covers one team per call, so fetch all 32 teams, combine the results, sort by points and keep the top 100.
- A player traded mid-season appears on more than one team, and each team only shows the stats they earned there. Add up a player's rows by `playerId` before sorting.
- `https://api-web.nhle.com/v1/skater-stats-leaders/current?categories=points&limit=100` returns the top scorers. It gives only one `value` per player (no games played, goals or assists), so it isn't enough on its own.
- `https://api.nhle.com/stats/rest/en/skater/summary` returned "Unsupported request" errors for every query we tried, so don't use it.

## Projection formula

Apply the same formula to goals, assists and points:

```
projected = (stat / games played) × total games in season
```

- An NHL regular season is 82 games.
- Round the result to the nearest whole number.
- Example: 40 points in 20 games → 40 / 20 = 2 → 2 × 82 = 164 projected points.

Keep this calculation in a single function that can be tested, and have every page use it rather than repeating the maths.

## Still to decide

- Tech stack (language, framework and hosting).
- How to get the list of 32 team codes: either keep a fixed list or fetch it from the API.
- Which team to show in the Team column for a player traded mid-season (e.g. their current team).
- How to handle a player with 0 games played (to avoid dividing by zero).
- How to round values that end in exactly .5.
