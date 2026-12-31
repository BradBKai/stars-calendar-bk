# Dallas Stars games calendar

An unofficial, free calendar of Dallas Stars regular-season and playoff games (date, start time, opponent, arena, US TV). It refreshes daily from the NHL's public schedule feed, so time changes, postponements and playoff games show up on their own. Times display in each phone's own time zone, and each game has a 30-minute reminder.

Not affiliated with the NHL or the Dallas Stars.

## Easiest: share this page

Send family this link: https://bradbkai.github.io/stars-calendar-bk/
They tap "Add to Google Calendar" or "Add to iPhone / Apple Calendar" and confirm.

## Subscribe manually (stays up to date)

Calendar link: `https://bradbkai.github.io/stars-calendar-bk/stars.ics`

**Android / Gmail / Google Calendar**
1. On a computer, open calendar.google.com and sign in.
2. On the left, next to "Other calendars", click **+** then **From URL**.
3. Paste the calendar link and click **Add calendar**.
4. On the phone, open Google Calendar, go to Settings, tap "Dallas Stars Games" and make sure **Sync** is on.

Google refreshes subscribed calendars on its own schedule, usually within a day.

**iPhone / iPad**
1. Settings > Apps > Calendar > Calendar Accounts > Add Account > Other > **Add Subscribed Calendar**.
   (On older iOS: Settings > Calendar > Accounts > Add Account > Other.)
2. Paste the calendar link, tap Next, then Save.

Or tap this link on the iPhone: `webcal://bradbkai.github.io/stars-calendar-bk/stars.ics`

## One-time import (no updates)

Download `stars.ics` and import it: Google Calendar on a computer > Settings > Import & export, or on iPhone open the file from Mail or Files and tap **Add All**. Imported games won't update if the schedule changes, so subscribing is better.

## How it works

`build_calendar.py` (Python standard library only) reads the NHL feed and writes `stars.ics`. A GitHub Action runs it every morning and commits the file when the schedule changed (or after 30 quiet days, so GitHub keeps the daily job switched on). It then asks GitHub Pages to republish the link above. If the feed returns no games, the existing calendar is kept.
