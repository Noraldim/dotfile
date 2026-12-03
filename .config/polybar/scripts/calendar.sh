#!/usr/bin/env bash
# Show this month's calendar as a notification (today highlighted)
python3 - <<'PY' | xargs -0 notify-send -a Calendar -t 8000 -h string:x-dunst-stack-tag:cal "$(date '+%A, %d %B %Y')"
import calendar, datetime
t = datetime.date.today()
c = calendar.TextCalendar(calendar.MONDAY)
lines = c.formatmonth(t.year, t.month).splitlines()[1:]
out = ['<span color="#cba6f7"><b>' + lines[0] + '</b></span>']
for l in lines[1:]:
    cells = [l[i:i+3] for i in range(0, len(l), 3)]
    cells = [f'<span background="#cba6f7" color="#11111b"><b>{c}</b></span>' if c.strip() == str(t.day) else c for c in cells]
    out.append(''.join(cells))
print('<tt>' + '\n'.join(out) + '</tt>', end='')
PY
