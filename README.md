# DS2002 Capstone: ACC Reality Check

We combine Bart Torvik ratings with ESPN game results and box scores to compare ACC records, opponent strength, recent form, efficiency, scoring concentration, and pregame favorites.

## Team

Henry, Ethan, Steve, Anya, Jiaxian.

## Public API

- Base URL: **https://cayc16.pythonanywhere.com**
- Interactive documentation: **https://cayc16.pythonanywhere.com/docs**
- Deployed and verified on December 18, 2026. No login or API key is required.

| Route | Returns |
|---|---|
| `/teams` | All 18 ACC teams with record, efficiency margin, average opponent Barthag, unrated-opponent count, snapshot date, and descriptive label. |
| `/teams/{team}` | One ACC team's summary and last five games. ESPN and Torvik names are accepted, ignoring case; unknown teams return 404. |
| `/games?date=YYYY-MM-DD` | Games on an Eastern date, including team names and scores. Invalid dates return 422. |
| `/matchup?a=Virginia&b=Duke` | Latest ratings, higher-Barthag favorite, and efficiency-margin gap (a minus b). Unknown teams return 404; identical teams return 400. |
| `/leaders?stat=points` | ACC players ranked per recorded appearance. Allowed stats: `points`, `rebounds`, `assists`, `steals`, `blocks`; unsupported stats return 400. Optional `limit` is 1–1000. |

Example:

```python
import requests

API_URL = "https://cayc16.pythonanywhere.com"
response = requests.get(f"{API_URL}/teams/Virginia", timeout=30)
response.raise_for_status()
print(response.json())
```

The API reads the uploaded SQLite database in read-only mode; it makes no requests to ESPN or Torvik. Its data does not automatically refresh. **December 18 refresh status:** the repository, Colab, and PythonAnywhere now use the refreshed database with December 18 ratings. The deployed file SHA256 matches both repository copies (`199bde85fa0472deb734d3a9b79b50c5aea859b31302e3ead6baf69b89d2ce8b`), passed SQLite integrity checks, and retains a deployment backup as `acc.before-1218-refresh.db`. Section 6 was rerun: all five public routes returned HTTP 200, all 18 team records reported December 18 ratings, error cases returned 404/400/422, and chart 4 was regenerated from public JSON. After rebuilding the pipeline, update the database on PythonAnywhere and reload the website.

Labels use average opponent Barthag 0.5 as the average-Division-I threshold. A strong record means win percentage at least 0.75. Labels describe the current sample rather than establish causation.

## Data and saved snapshot

- Torvik CSV source: https://barttorvik.com/2027_team_results.csv
- Saved Torvik snapshots: December 16, 17, and 18, 2026, under `data/`. The notebook uses the saved December 18 snapshot for Q1–Q4, avoiding the live source's HTTP 403 error; all three snapshots are retained for Q6, which only uses strictly earlier dates.
- ESPN scoreboard: https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/scoreboard
- ESPN summaries: https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary
- The included database was built on December 18, 2026 and covers completed games from November 1 through December 17, 2026. Start times are converted to America/New_York before deriving game dates.

| SQLite table | Unit | Rows |
|---|---|---:|
| `teams` | Team appearing in the games | 171 |
| `team_crosswalk` | Source name | 204 |
| `games` | Completed game | 215 |
| `team_games` | Team per game | 430 |
| `player_games` | Recorded player appearance | 4,665 |
| `ratings` | Team per snapshot date | 1,095 |

These include 216 ACC team-games. `acc.db` is the project database; `api/acc.db` is an identical deployment copy placed beside `api/main.py`. Keep the two copies synchronized when updating data. The database passed SQLite integrity checks and repeated loads preserved row counts.

The December 18 refresh adds 365 rating rows. It brings all 18 ESPN game counts into agreement with Torvik; Q1 correlation is 0.57, Q2 schedule-rank correlation is 0.98, Q3 has 13 teams with declining recent margin, and Q4 gap-versus-schedule correlation is -0.84. Q5 scoring shares are unchanged.

Q6 has only one eligible game with a strictly earlier saved snapshot: Duke versus Grambling State on December 17. The favorite won, but 1/1 accuracy is not evidence of reliable predictive performance; 214 earlier games lack pregame snapshots.

## Run the notebook

Open `2026_11_18_—_ACC_Reality_Check_Starter_—_Template.ipynb` in Google Colab. Make the repository's saved CSVs available under `/content/ds2002-Capstone/data` (the current Torvik cell restores them from GitHub when needed), then execute the pipeline cells in order. ESPN responses are cached in that directory. Section 6 calls the public API above using `requests` and draws chart 4 from its JSON.

Before final submission, restart the runtime, run all cells in order, and save the outputs. Q1–Q6 and charts 1–3 were rerun against the December 18 rating snapshot and 216 ACC team-games. Their written responses and the decision log were updated; existing SQL structure and teammate contributions were preserved. The completed-game cutoff is fixed at December 17 for reproducibility.

## Run the API locally

Use Python 3.10 or later. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r api/requirements.txt
python -m uvicorn main:app --app-dir api --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/docs. The database path is resolved relative to `main.py`, so it does not depend on the server's working directory. `ACC_DB_PATH` can override it if needed.

The PythonAnywhere deployment uses `/home/cayc16/my_fastapi/main.py` and the adjacent `acc.db`. The prior application was backed up as `main.before-capstone.py`.

## Final submission items still to complete

- Have a teammate who did not write the API independently run the public API calls and chart 4.
- Complete the five reflection paragraphs in notebook section 7, with all members contributing.
- Add the recorded presentation link to notebook section 8 and this README. The recording must include every member and run no longer than eight minutes.
