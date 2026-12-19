"""Merge FotMob team calendars into one calendar (matches.ics)."""
import re, sys, urllib.request, datetime

TEAMS = {
    "الاتحاد": 8577,
    "مان سيتي": 8456, "آرسنال": 9825, "ليفربول": 8650,
    "تشيلسي": 8455, "مان يونايتد": 10260, "توتنهام": 8586,
    "برشلونة": 8634,
    "يوفنتوس": 9885, "إنتر": 8636, "ميلان": 8564,
}
COMP_AR = {
    "Saudi Pro League": "الدوري السعودي", "King's Cup": "كأس الملك",
    "Saudi Super Cup": "السوبر السعودي",
    "AFC Champions League Elite": "دوري أبطال آسيا للنخبة",
    "AFC Champions League Elite West": "دوري أبطال آسيا للنخبة",
    "AFC Champions League": "دوري أبطال آسيا",
    "Premier League": "الدوري الإنجليزي", "FA Cup": "كأس الاتحاد الإنجليزي",
    "EFL Cup": "كأس الرابطة الإنجليزية", "League Cup": "كأس الرابطة الإنجليزية",
    "Carabao Cup": "كأس الرابطة الإنجليزية", "Community Shield": "الدرع الخيرية",
    "LaLiga": "الدوري الإسباني", "Copa del Rey": "كأس ملك إسبانيا",
    "Super Cup": "السوبر", "Supercopa de España": "السوبر الإسباني",
    "Serie A": "الدوري الإيطالي", "Coppa Italia": "كأس إيطاليا",
    "Super Cup Italy": "السوبر الإيطالي", "Supercoppa Italiana": "السوبر الإيطالي",
    "Champions League": "دوري أبطال أوروبا", "Europa League": "الدوري الأوروبي",
    "Conference League": "دوري المؤتمر", "UEFA Super Cup": "السوبر الأوروبي",
    "FIFA Club World Cup": "كأس العالم للأندية", "Club Friendlies": "ودية",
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
    added, comps = 0, {}
    for ev in evs:
        start = field(ev, "DTSTART")
        url = field(ev, "URL") or field(ev, "DESCRIPTION")
        m = re.search(r"/match/(\d+)", url)
        key = m.group(1) if m else start + field(ev, "SUMMARY")
        desc = field(ev, "DESCRIPTION")
        comp = desc.split("\\n")[-1].strip() if "\\n" in desc else ""
        comps[comp] = comps.get(comp, 0) + 1
        if key in seen:
            continue
        seen.add(key)
        ev = re.sub(r"BEGIN:VALARM.*?END:VALARM\n?", "", ev, flags=re.S)  # no 15-min alerts
        if comp:
            ar = COMP_AR.get(comp, comp)
            ev = re.sub(r"^(SUMMARY:.*)$", lambda mm: mm.group(1) + " | " + ar, ev, count=1, flags=re.M)
        events.append((start, ev))
        added += 1
    report.append(f"{team}: {len(evs)} matches ({added} new)\n  " + "\n  ".join(f"{c or '?'}: {n}" for c, n in sorted(comps.items(), key=lambda x: -x[1])))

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
