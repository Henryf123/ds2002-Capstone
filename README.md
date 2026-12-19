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

## Reflection

• The crosswalk. Which names failed to match, how did you fix them, and what would have happened to your answers if one ACC school had gone unmatched? 

Before manual mappings, 11 ESPN names did not match Torvik: Adams State, American University, Grambling, Long Island University, Loyola Maryland, Miami, Ole Miss, SE Louisiana, Texas A&M-Corpus Christi, UAlbany and UConn. Our name-cleaning function (lowercasing, "&" to "and", "St." to "State", stripped punctuation) ran first and could not resolve these. We mapped ten by hand in a MANUAL_FIXES dictionary to their Torvik names: American, Grambling St., LIU, Loyola MD, Miami FL, Mississippi, Southeastern Louisiana, Texas A&M Corpus Chris, Albany and Connecticut. Printing the unmatched list before and after showed it drop from 11 names to one. Adams State stayed unmatched on purpose, since it is a Division II school with no Torvik rating, and borrowing another team's rating would have invented data. Its games stayed in the data with a missing opponent rating.

Miami was the only ACC school that failed the automatic match, because ESPN's "Miami" is not Torvik's "Miami FL". The other fixes mattered too, as they restored ratings for 11 ACC team-games, including games against UConn (Barthag 0.939) and Ole Miss (0.920). Without them, those opponents would have counted as unrated, and two ACC schedules would have looked easier than they were. The Grambling fix created the only game Q6 could test.

“What would have happened if an ACC school went unmatched?”

An unmatched ACC school would have damaged our answers without producing any error. Miami's 13 games would have silently dropped out of every query that joins to ratings. Q1, Q2 and Q4 would have covered 17 teams and lost the team with the third-best efficiency margin (+26.9), and the API's /teams route would have shown Miami with no rating. In Q1, games against the missing school would also have been counted as non-Division I games for other ACC teams, which could hide a real mismatch with Torvik's records. In Q2, those games would have appeared as unrated opponents, so every ACC team that played it would have averaged over fewer games. Because none of this raises an error, we added assertions that exactly 18 ACC schools have a Torvik name and that no Torvik name is matched twice. If either fails, the pipeline stops.

• A pipeline decision. Choose one decision, such as how you handled unrated opponents, how you estimated possessions, or how you assigned game dates. What else could you have done, and how might your results have changed?

We retained games against unrated opponents but excluded missing ratings from the average opponent Barthag. California played 12 games, including Adams State, so its record includes all 12 while its opponent-strength average uses 11 rated opponents. If we had given Adams State a Barthag of zero, California's average opponent Barthag would have fallen from 0.531 to 0.487, and its schedule rank would have dropped from 10th to 13th of 18, based on one game against a team with no rating at all. Dropping the entire game would also change California’s record, scoring totals, and efficiency calculations. Keeping the game and reporting the missing-rating count preserves the observed results while making the limitation visible.

• Trust. If your pipeline ran automatically every morning for the rest of the season, what would break first, and how would you find out?

The first problem would probably be outdated Torvik data. Since we use saved CSV files to avoid the HTTP 403 error, the pipeline might run successfully without actually collecting new ratings. Another problem is that the snapshot date (December 18) and the game cutoff date (December 17) are fixed in our code. Running the notebook every day would not necessarily update our data or add new games. The API could also become outdated because we have to manually upload a new acc.db file to PythonAnywhere and reload the website. To catch these problems, we could check whether the latest rating snapshot is from the current day and whether the latest game is more than two days old. We could also set up an automatic check of the /teams endpoint to make sure the API is using the latest data. In addition, we would monitor failed requests, unmatched team names, duplicate records, and unexpected changes in row counts. Changes to ESPN's response format could also cause problems with our code. These checks would help us identify problems early instead of assuming that everything is working just because the notebook runs without errors.

• Your numbers and Torvik's. Describe a place where your own calculation and Torvik's rating told different stories. Which did you believe, and why?

Louisville illustrates why records and ratings can tell different stories. It was 8-4, tied 15th among ACC teams by win percentage, but fourth in adjusted efficiency margin at +23.1. Our opponent-strength calculation also placed Louisville’s schedule first, with an average opponent Barthag of 0.688. Its raw efficiency margin was only +11.9. For comparing underlying performance across different schedules, we gave more weight to the adjusted rating, while treating the record as the correct description of actual wins and losses. Neither measure guarantees future results. Most of Louisville's gap is on defense, as our raw numbers show 104.2 points allowed per 100 possessions, against Torvik's adjusted 97.8. Syracuse is the mirror image, at +27.5 raw and only +14.5 adjusted, against the weakest schedule in the conference (0.396). We found this pattern across all 18 teams, the gap between raw and adjusted margin has a correlation of -0.84 with average opponent Barthag. Raw efficiency does not account for differences in opponent strength, while Torvik's adjusted ratings help reduce this bias. We hold this loosely, because 11 to 13 games is a small sample.

• Teamwork. How did your team divide the work, and what would you change with another week?

Our team divided the work by splitting it into multiple parts. Such as for example a team member completing the data cleaning. While another did transform, while another did the questions. Overall we divided the work in equal parts where each team member did around the same amount of work to prevent one team member from doing all the work for the project. This allowed us to work efficiently and effectively, however an issue that did arise with this was how much the current work required the previous works such as transform and data cleaning. If we were given another week we would have made a better schedule in particular for transform and data cleaning as we struggled with getting a working schedule that allowed us to get the cleaning and transformation done in a timely manner. 


## Presentation Video

- Recorded team presentation: https://drive.google.com/file/d/1OdqBV7vUvxM92O7B1O-AI1S1v1Frac6j/view?usp=sharing
