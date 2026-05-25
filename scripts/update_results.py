#!/usr/bin/env python3
"""
Fetch latest 2026 FIFA World Cup results from ESPN's public scoreboard API
and write them to data/results.json. Designed to run from GitHub Actions
on an hourly cron, but works fine locally.

The site reads data/schedule.json (committed once) and data/results.json
(updated by this script). Each match in results is keyed by the matchId
used in schedule.json.
"""
import json
import re
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEDULE_PATH = ROOT / 'data' / 'schedule.json'
RESULTS_PATH = ROOT / 'data' / 'results.json'

TOURNAMENT_START = datetime(2026, 6, 11, tzinfo=timezone.utc)
TOURNAMENT_END = datetime(2026, 7, 20, tzinfo=timezone.utc)

ESPN_URL = 'https://site.api.espn.com/apis/site/v2/sports/soccer/fifa.world/scoreboard?dates={ymd}'

# ESPN -> our team name normalization. ESPN uses some different forms.
NAME_MAP = {
    'United States': 'USA',
    'USA': 'USA',
    'South Korea': 'South Korea',
    'Korea Republic': 'South Korea',
    'IR Iran': 'Iran',
    'Iran': 'Iran',
    'Cote d\'Ivoire': 'Ivory Coast',
    "Cote d'Ivoire": 'Ivory Coast',
    'Côte d\'Ivoire': 'Ivory Coast',
    "Côte d'Ivoire": 'Ivory Coast',
    'Czechia': 'Czech Republic',
    'Czech Republic': 'Czech Republic',
    'Bosnia and Herzegovina': 'Bosnia & Herzegovina',
    'Bosnia & Herzegovina': 'Bosnia & Herzegovina',
    'DR Congo': 'DR Congo',
    'Congo DR': 'DR Congo',
    'Türkiye': 'Turkey',
    'Turkiye': 'Turkey',
    'Cabo Verde': 'Cape Verde',
    'Cape Verde': 'Cape Verde',
    'Curacao': 'Curacao',
    'Curaçao': 'Curacao',
}


def fetch_json(url, retries=3, backoff=2):
    last_err = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'wc26-site-updater/1.0'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as e:
            last_err = e
            if attempt < retries - 1:
                time.sleep(backoff ** attempt)
    raise last_err


def normalize_team(name):
    if not name:
        return ''
    name = name.strip()
    return NAME_MAP.get(name, name)


def load_schedule():
    return json.loads(SCHEDULE_PATH.read_text())


def date_range():
    """Yield YYYYMMDD strings to query, only for tournament days."""
    today = datetime.now(timezone.utc).date()
    # Only fetch from tournament start through tomorrow (don't waste API calls)
    start = max(TOURNAMENT_START.date(), today - timedelta(days=1))
    end = min(TOURNAMENT_END.date(), today + timedelta(days=2))
    if start > end:
        # Tournament not in window
        return
    d = start
    while d <= end:
        yield d.strftime('%Y%m%d')
        d += timedelta(days=1)


def fetch_all_events():
    """Returns list of normalized ESPN events."""
    events = []
    for ymd in date_range():
        try:
            data = fetch_json(ESPN_URL.format(ymd=ymd))
        except Exception as e:
            print(f"WARN: failed to fetch {ymd}: {e}", file=sys.stderr)
            continue
        for ev in data.get('events', []):
            ne = parse_event(ev)
            if ne:
                events.append(ne)
    return events


def parse_event(ev):
    """Extract what we need from one ESPN event."""
    try:
        comp = ev['competitions'][0]
        competitors = comp.get('competitors', [])
        if len(competitors) != 2:
            return None
        # ESPN orders home/away — figure out which is which
        home = next((c for c in competitors if c.get('homeAway') == 'home'), competitors[0])
        away = next((c for c in competitors if c.get('homeAway') == 'away'), competitors[1])
        home_team = normalize_team(home.get('team', {}).get('displayName', ''))
        away_team = normalize_team(away.get('team', {}).get('displayName', ''))
        home_score = home.get('score')
        away_score = away.get('score')
        # Date as UTC datetime
        date_iso = ev.get('date', '')
        dt = datetime.fromisoformat(date_iso.replace('Z', '+00:00'))
        # Status
        status = comp.get('status', {})
        state = status.get('type', {}).get('state', 'pre')  # pre, in, post
        detail = status.get('type', {}).get('shortDetail', '')
        # Status mapping
        if state == 'post':
            status_label = 'FT'
        elif state == 'in':
            status_label = 'LIVE'
        else:
            status_label = ''
        # Winner
        winner = None
        if state == 'post' and home_score is not None and away_score is not None:
            try:
                hs, as_ = int(home_score), int(away_score)
                if hs > as_: winner = home_team
                elif as_ > hs: winner = away_team
                # If draw and there's a shootout, ESPN puts a winner flag
                else:
                    if home.get('winner'): winner = home_team
                    elif away.get('winner'): winner = away_team
            except (ValueError, TypeError):
                pass
        # Score string
        score = None
        if home_score is not None and away_score is not None:
            score = f"{home_score}-{away_score}"
        # Minute (for live)
        minute = None
        if state == 'in':
            minute = status.get('displayClock') or detail
        return {
            'home_team': home_team,
            'away_team': away_team,
            'home_score': home_score,
            'away_score': away_score,
            'score': score,
            'status': status_label,
            'winner': winner,
            'minute': minute,
            'date_utc': dt,
        }
    except (KeyError, IndexError, ValueError) as e:
        print(f"WARN: failed to parse event: {e}", file=sys.stderr)
        return None


def match_to_event(match, events):
    """Find the ESPN event corresponding to a schedule match. Returns the event or None.

    Match keys: matchId + ET date + team names. Events have UTC dates and team names.
    We match by: same ET date (converted from UTC) AND both teams present.
    For knockout placeholders, we can't team-match yet; skip.
    """
    if match.get('isPlaceholder'):
        # Try to resolve via stage+venue+date — ESPN may have the actual teams once filled
        # Use date match + check if any ESPN event happens at that venue on that day with no team-overlap to our known matches
        return None  # handled in pass 2
    teams = [t.strip() for t in match['match'].split(' vs ')]
    if len(teams) != 2:
        return None
    t1, t2 = teams[0], teams[1]
    # ET date as date-only
    et_date_str = match['date']  # e.g., 'Thursday, June 11'
    try:
        parts = et_date_str.split(', ')[1]
        match_date = datetime.strptime(parts + ' 2026', '%B %d %Y').date()
    except (IndexError, ValueError):
        return None
    for ev in events:
        # Convert UTC to ET (rough: UTC - 4 in summer)
        ev_et_date = (ev['date_utc'] - timedelta(hours=4)).date()
        if ev_et_date != match_date:
            continue
        ev_teams = {ev['home_team'], ev['away_team']}
        if t1 in ev_teams and t2 in ev_teams:
            # Note: order may be flipped — record which is home in our match
            return (ev, ev['home_team'] == t1)
    return None


def resolve_knockout_match(match, events):
    """For placeholder knockout matches, find ESPN event at same date+venue."""
    if not match.get('isPlaceholder'):
        return None
    try:
        parts = match['date'].split(', ')[1]
        match_date = datetime.strptime(parts + ' 2026', '%B %d %Y').date()
    except (IndexError, ValueError):
        return None
    # Use date + time to disambiguate (ESPN events on same day at same venue would clash)
    try:
        t = datetime.strptime(match['time_et'].replace(' ET', ''), '%I:%M %p')
        match_dt_et = datetime.combine(match_date, t.time())
    except ValueError:
        match_dt_et = None
    candidates = []
    for ev in events:
        ev_et_dt = ev['date_utc'] - timedelta(hours=4)
        if ev_et_dt.date() == match_date:
            # Time within 30 min
            if match_dt_et is None or abs((ev_et_dt.replace(tzinfo=None) - match_dt_et).total_seconds()) <= 1800:
                candidates.append(ev)
    if len(candidates) == 1:
        return (candidates[0], True)
    return None


def build_results(schedule, events):
    """Build the results dict keyed by matchId."""
    results = {}
    for m in schedule:
        # First pass: exact team match
        hit = match_to_event(m, events)
        # Second pass: knockout placeholder resolution
        if not hit:
            hit = resolve_knockout_match(m, events)
        if not hit:
            continue
        ev, home_matches = hit
        entry = {}
        if m.get('isPlaceholder'):
            # Provide team overrides; preserve original "home/away" mapping from our schedule
            entry['homeOverride'] = ev['home_team']
            entry['awayOverride'] = ev['away_team']
        # Only record score for matches that are live or finished — pre-match ESPN returns "0-0"
        if ev['status'] in ('LIVE', 'FT') and ev['score']:
            entry['score'] = ev['score'] if home_matches else flip_score(ev['score'])
        if ev['status']:
            entry['status'] = ev['status']
        if ev['winner']:
            entry['winner'] = ev['winner']
        if ev.get('minute') and ev['status'] == 'LIVE':
            entry['minute'] = ev['minute']
        if entry:
            results[m['matchId']] = entry
    return results


def flip_score(s):
    parts = s.split('-')
    if len(parts) == 2:
        return f"{parts[1]}-{parts[0]}"
    return s


def main():
    schedule = load_schedule()
    print(f"Loaded {len(schedule)} matches from schedule.json")

    events = fetch_all_events()
    print(f"Fetched {len(events)} events from ESPN")

    results = build_results(schedule, events)
    print(f"Built {len(results)} result entries")

    payload = {
        'last_updated': datetime.now(timezone.utc).isoformat(),
        'source': 'ESPN scoreboard API',
        'matches': results,
    }

    RESULTS_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n')
    print(f"Wrote {RESULTS_PATH}")


if __name__ == '__main__':
    main()
