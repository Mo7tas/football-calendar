"""Merge FotMob team calendars into one calendar (matches.ics)."""
import re, sys, urllib.request, datetime

TEAMS = {
    "الاتحاد": 8577,
    "مان سيتي": 8456, "آرسنال": 9825, "ليفربول": 8650,
    "تشيلسي": 8455, "مان يونايتد": 10260, "توتنهام": 8586,
    "برشلونة": 8634,
    "يوفنتوس": 9885, "إنتر": 8636, "ميلان": 8564,
}
URL = "https://pub.fotmob.com/prod/pub/api/v2/calendar/team/{}.ics"

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")

def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).replace("\r\n", "\n")

def field(ev, name):
    m = re.search(r"^" + name + r"(?:;[^:\n]*)?:(.*)$", ev, re.M)
    return m.group(1).strip() if m else ""

events, seen, report = [], set(), []
for team, tid in TEAMS.items():
    try:
        text = unfold(fetch(URL.format(tid)))
    except Exception as e:
        print(f"FAILED {team}: {e}")
        sys.exit(1)  # keep the previous matches.ics untouched
    evs = re.findall(r"BEGIN:VEVENT\n.*?\nEND:VEVENT", text, re.S)
    if not evs:
        print(f"EMPTY {team}")
        sys.exit(1)
    added = 0
    for ev in evs:
        start = field(ev, "DTSTART")
        summ = field(ev, "SUMMARY")
        key = field(ev, "UID") or (start + summ)
        alt = start + "|" + "".join(sorted(re.sub(r"[^a-z]", " ", summ.lower()).split()))
        if key in seen or alt in seen:
            continue
        seen.update({key, alt})
        events.append((start, ev))
        added += 1
    comps = sorted({field(e, "DESCRIPTION")[:70] or field(e, "LOCATION")[:70] for e in evs})
    report.append(f"{team}: {len(evs)} matches ({added} new)\n  " + "\n  ".join(comps[:25]))

events.sort()
now = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Mo7tas//football//AR",
       "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
       "X-WR-CALNAME:⚽ مبارياتي", "X-WR-TIMEZONE:Asia/Riyadh",
       "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
out += [ev for _, ev in events]
out.append("END:VCALENDAR")
open("matches.ics", "w", encoding="utf-8", newline="\r\n").write("\n".join(out) + "\n")
open("report.txt", "w", encoding="utf-8").write(f"updated {now}\ntotal {len(events)}\n\n" + "\n\n".join(report) + "\n\nSAMPLE:\n" + (events[-1][1] if events else ""))
print(f"OK {len(events)} matches")
