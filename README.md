# 2026 FIFA World Cup — Live Schedule Site

A static site that lists all 104 matches with U.S. broadcast networks and auto-updates with live scores and resolved knockout matchups as the tournament progresses.

- `index.html` — the page itself (vanilla HTML/CSS/JS, no build step)
- `data/schedule.json` — all 104 matches, dates, venues, networks (committed once)
- `data/results.json` — scores and bracket resolutions (updated by GitHub Actions)
- `scripts/update_results.py` — fetches the latest from ESPN's public scoreboard API
- `.github/workflows/update-results.yml` — runs the updater every 15 minutes during the tournament

## Deploy to GitHub Pages

1. Create a new public repo on GitHub (e.g. `world-cup-2026`).
2. From this folder:

   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin git@github.com:YOUR-USERNAME/world-cup-2026.git
   git push -u origin main
   ```

3. On GitHub, go to **Settings → Pages**, set **Source** to **Deploy from a branch**, **Branch** to `main` / `/ (root)`, save. Your site goes live at `https://YOUR-USERNAME.github.io/world-cup-2026/` within a minute.
4. Go to **Settings → Actions → General** and confirm **Workflow permissions** is set to **Read and write permissions** (so the bot can commit the updated `results.json`).
5. Trigger the first run manually: **Actions** tab → **Update World Cup results** → **Run workflow**. After it succeeds, the site will refresh on its own every 15 minutes.

## How the auto-update works

The GitHub Action runs on a 15-minute cron. Each run:

1. Calls ESPN's public scoreboard endpoint for today (and ±1 day) — no API key needed.
2. Matches each ESPN event to one of the 104 schedule entries by date + team names. For knockout slots like "Match 73 winners," it matches by date + venue + kickoff time.
3. Writes any new scores, statuses (`LIVE`, `FT`), and resolved team names to `data/results.json`.
4. If the file changed, commits and pushes — which triggers a Pages rebuild.

The page itself also re-fetches `results.json` every 2 minutes while it's open, so visitors don't need to reload manually.

Outside the June 11 – July 19 window, the updater is a no-op — it won't burn Actions minutes.

## Run the updater locally

```bash
python3 scripts/update_results.py
```

## Customize

- **Add your own styling:** edit `index.html` — all CSS is inline at the top.
- **Change update frequency:** edit the `cron` line in `.github/workflows/update-results.yml`. GitHub minimum is 5 minutes. 15-minute is a good balance — live ESPN updates within 1–2 minutes of a goal, so the worst-case lag on the site is ~15 min.
- **Custom domain:** add a `CNAME` file with your domain and configure DNS per GitHub's Pages docs.

## What if ESPN changes their API?

The script depends on an unofficial-but-stable ESPN endpoint that's been used by community projects for years. If it breaks, you'll see the script fail in the Actions tab — `data/results.json` keeps its last good state, so the site stays up. Swap in an alternate source (football-data.org, TheSportsDB, etc.) by editing `scripts/update_results.py`.
