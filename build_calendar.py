"""Build a Dallas Stars schedule calendar (.ics) from the NHL public schedule feed.

Standard library only, so it runs anywhere (including GitHub Actions) with no installs.
Usage: python build_calendar.py [output_path] [--force]
The file is only rewritten when the schedule changed; --force rewrites it anyway.
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

TEAM = "DAL"
FEED = f"https://api-web.nhle.com/v1/club-schedule-season/{TEAM}/now"  # redirects to current season
GAME_TYPES = {2: "", 3: "Playoffs: "}  # 1 = preseason (skipped), 2 = regular season, 3 = playoffs
GAME_LENGTH = timedelta(hours=3)
REMINDER_MINUTES = 30


def fetch_games():
    req = urllib.request.Request(FEED, headers={"User-Agent": "stars-calendar/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)["games"]


def esc(text):
    # RFC 5545 text escaping
    return text.replace("\\", "\\\\").replace(";", r"\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    # RFC 5545: lines over 75 octets are folded with CRLF + space
    out, raw = [], line.encode("utf-8")
    while len(raw) > 75:
        cut = 75 if not out else 74
        while (raw[cut] & 0xC0) == 0x80:  # don't split a multi-byte character
            cut -= 1
        out.append(raw[:cut].decode("utf-8"))
        raw = raw[cut:]
    out.append(raw.decode("utf-8"))
    return "\r\n ".join(out)


def team_name(t):
    return f"{t['placeName']['default']} {t['commonName']['default']}"


def build_event(g, stamp):
    home = g["homeTeam"]["abbrev"] == TEAM
    opp = g["awayTeam"] if home else g["homeTeam"]
    prefix = GAME_TYPES[g["gameType"]]
    summary = f"{prefix}Stars {'vs' if home else '@'} {opp['commonName']['default']}"

    us_tv = sorted({b["network"] for b in g.get("tvBroadcasts", []) if b.get("countryCode") == "US"})
    desc = [f"{'Home' if home else 'Away'} game vs the {team_name(opp)}."]
    if us_tv:
        desc.append("US TV: " + ", ".join(us_tv))

    lines = [
        "BEGIN:VEVENT",
        f"UID:nhl-{g['id']}@stars-calendar",
        f"DTSTAMP:{stamp}",
        f"SUMMARY:{esc(summary)}",
        f"LOCATION:{esc(g['venue']['default'])}",
        f"DESCRIPTION:{esc(chr(10).join(desc))}",
    ]
    if g.get("gameScheduleState") == "TBD":
        # Time not set yet: show as an all-day event on the game date
        day = datetime.strptime(g["gameDate"], "%Y-%m-%d")
        lines += [f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}"]
    else:
        # UTC times: every phone shows them in its own local time zone
        start = datetime.strptime(g["startTimeUTC"], "%Y-%m-%dT%H:%M:%SZ")
        lines += [f"DTSTART:{start:%Y%m%dT%H%M%SZ}", f"DTEND:{start + GAME_LENGTH:%Y%m%dT%H%M%SZ}"]
    if g.get("gameScheduleState") in ("PPD", "CNCL"):
        lines.append("STATUS:CANCELLED")
    lines += [
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        f"DESCRIPTION:{esc(summary)}",
        f"TRIGGER:-PT{REMINDER_MINUTES}M",
        "END:VALARM",
        "END:VEVENT",
    ]
    return lines


def build_calendar(games):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//stars-calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:Dallas Stars Games",
        "X-WR-CALDESC:Dallas Stars schedule (unofficial). Updated daily.",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for g in sorted(games, key=lambda g: g["startTimeUTC"]):
        if g["gameType"] in GAME_TYPES:
            lines += build_event(g, stamp)
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def without_stamps(text):
    # DTSTAMP changes on every build, so leave it out when comparing calendars
    return re.sub(r"^DTSTAMP:.*\n", "", text, flags=re.M)


def read_existing(path):
    try:
        with open(path, encoding="utf-8", newline="") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def main(args):
    force = "--force" in args
    paths = [a for a in args if a != "--force"]
    out = paths[0] if paths else "stars.ics"

    games = [g for g in fetch_games() if g["gameType"] in GAME_TYPES]
    if not games:
        # Feed outage, or next season isn't published yet: never wipe subscribers' calendars
        print(f"::warning::NHL feed returned no games, kept the existing {out}")
        return

    calendar = build_calendar(games)
    if not force and without_stamps(calendar) == without_stamps(read_existing(out)):
        print(f"No schedule changes ({len(games)} games)")
        return
    with open(out, "w", encoding="utf-8", newline="") as f:
        f.write(calendar)
    print(f"Wrote {out} with {len(games)} games")


if __name__ == "__main__":
    main(sys.argv[1:])
