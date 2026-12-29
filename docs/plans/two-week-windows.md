# Plan: year rollover and discount windows that are not 7 days

Status: implemented (steps 1-5). Written 2026-12-28 against `origin/main` at `9345354`.

## Background

The window 2026-12-29 to 2027-01-12 is 14 days long and crosses New Year. It is
already archived with correct dates. Windows of 14 days also exist from 2025-07-15
to 2025-09-23, so the prediction model already has some in its history.

Problems found:

1. `_predicted_week()` (`src/backend/build_predictions.py`) copies the latest
   window's length, so the live prediction says January 12 - 26, not 12 - 19.
2. `AllWeeksSidebar.astro` removes the year from the predicted label with a regex
   and renders it in the latest week's year group: "January 12 - 26" is under 2026.
3. `parse_date_range()` (`src/backend/step2_map_items.py`) always uses
   `datetime.now().year`, then drops the year from its result, and
   `normalize_week()` guesses it again. Results:
   - `12-29 01-12` run on 2027-01-02 becomes `2027-12-29`.
   - `01-05 01-12` run in late December becomes January of the year that is ending.
   - `discord_event.event_to_date_range()` knows the real year and discards it.
4. Page wording and displays assume every window is one week.

## Rules

- One function resolves years. Everything after it carries full dates.
- An explicit year always wins.
- With no year, assume the current year at runtime, corrected at the boundary:
  of last/this/next year, use the one whose start date is nearest to today. This
  equals the current year except around New Year. A plain current-year assumption
  cannot work there (it is what causes problem 3). The scraper's
  `week_id_from_range()` in WRFrontiersDB already uses an equivalent rule.
- The end year is the start year, plus one if the end month/day is before the start.
- Labels are formatted from the resolved dates. The year is omitted only at display
  time, and only where the surroundings already show the right year. No code
  removes a year from a finished string.

## Step 1: resolve years in one place (backend)

`src/backend/week_dates.py`
- Add `resolve_week(start, end, *, today=None) -> week dict`, where each side is
  (month, day, optional year). `today` is a parameter so tests need no clock patch.
- Use it in `normalize_week()` for both year-less paths (dict and string), replacing
  the current-year guesses and the hardcoded "2026"/"2027" check.

`src/backend/step2_map_items.py`
- `parse_date_range()` accepts `mm-dd mm-dd` and `yyyy-mm-dd yyyy-mm-dd`, calls
  `resolve_week()`, and returns the full dict including years.

`src/backend/discord_event.py`, `run.py`
- `event_to_date_range()` returns `yyyy-mm-dd yyyy-mm-dd`.
- `resolve_inputs()` compares resolved weeks, not strings, so a manual `mm-dd` range
  matching the event does not log a false "differs" warning.
- Update the `target_date_range` help text in `run.py`, `all.yml`, `map.yml`.

`mm-dd` input stays valid, so the News-Scraper needs no change.

Tests: new `tests/test_week_dates.py`, updated `tests/test_discord_event.py`.

| Input | Today | Expected start / end |
|---|---|---|
| `12-29 01-12` | 2026-12-28 | 2026-12-29 / 2027-01-12 |
| `12-29 01-12` | 2027-01-02 | 2026-12-29 / 2027-01-12 |
| `01-05 01-12` | 2026-12-30 | 2027-01-05 / 2027-01-12 |
| `06-16 06-23` | 2026-06-12 | 2026-06-16 / 2026-06-23 |
| `2025-07-15 2025-07-29` | any | unchanged |

## Step 2: predicted window length

`src/backend/build_predictions.py`
- `_predicted_week()`: start = latest end (unchanged). Length = the most common
  length of the latest 8 windows; on a tie, the shorter one. If two-week windows
  become normal, the prediction follows by itself.
- Correct the docstring here and the "same length" line in `docs/PREDICTIONS.md`.

Tests: one 14-day window after 7-day ones predicts 7 days (2027-01-12 to
2027-01-19); mostly 14-day history predicts 14.

## Step 3: labels and sidebar (frontend)

- `AllWeeksSidebar.astro`: replace the `predictedLabel` prop with the structured
  `predictedWeek`. Group it by `weekYear()` like any other week, creating the 2027
  group if needed, and label it with `formatWeek(week, 'short')`. It then reads
  "Jan 12 - 19" under 2027. Update both callers: `DiscountPage.astro`,
  `predictions.astro`. Keep it visible when there are no archived weeks in its year.
- `predictions-og.astro`: replace its year regex with a `formatWeek` style.
- `weekDates.js`: remove the year-guessing branches if every entry in the data files
  has explicit years (true for `archive/discounts/`; check `weeks.json` and
  `week_grids/`). Otherwise apply the same rule as step 1.

## Step 4: wording and displays

- `predictions.astro`: replace "may be up to two weeks away" with text that does not
  state a duration, or compute it from the dates.
- `history.astro`: say "last 15 discount periods", since the scoreboard counts
  windows. Same for the counts in `methodology.astro` ("last N weeks").
- `items.astro`: "This week" becomes "Current"; the percentage tooltip says "discount
  periods". Averages and "weeks since" stay in calendar weeks.
- `DiscountTimeline.astro`: show a small "2 wks" tag on windows longer than 7 days,
  using the dates in `weeks.json`.
- `WeeklyIncome.astro`: keep income per 7 days. When the selected target window is
  longer, add a line with the total for the whole window (income x days / 7), and
  update `docs/WEEKLY_INCOME.md`.

## Step 5: overlapping windows

If WRF edits the post mid-window (e.g. to "January 5-12"), the pipeline would archive
an overlapping second week. In `step3_archive_gen_grid.py`, print a `[WARN]` naming
both windows. Do not block: it may be a genuine change.

## Not changing

The prediction model keeps counting waits in calendar weeks. Counting windows
instead gave the same top 5 robots; it changed the top titans (Alpha, Grim to Grim,
Norna). One new long window is too little evidence to choose. Revisit if more come.

## Verify and ship

1. Fast-forward local `main` (it is 8 commits behind), then branch.
2. Run the Python tests. `src/backend/requirements.txt` must be installed; the
   system Python on home-server lacks `python-dotenv`.
3. Regenerate with `python src/backend/build_predictions.py` (needs the
   WRFrontiersDB-Data clone). Expect the date range to change and the robots, titans
   and odds to stay the same, unless Data has moved.
4. `npm run build`, then check the sidebar, `/predictions`, `/predictions-og`,
   `/history`, `/items`, `/timeline` and the calculator.
5. Open a PR. After merge, run `deploy.yml` and check the live pages.

Suggested commits: steps 1, 2 and 3 separately, then 4 and 5. Steps 1-3 are the bugs.
Until step 1 is live, do not re-run **All** for this window after December 31.
