"""Merge FotMob team calendars into one calendar (matches.ics)."""
import re, sys, os, json, urllib.request, urllib.parse, datetime

TEAMS = {
    "الاتحاد": 8577,
    "مان سيتي": 8456, "آرسنال": 9825, "ليفربول": 8650,
    "تشيلسي": 8455, "مان يونايتد": 10260, "توتنهام": 8586,
    "برشلونة": 8634, "ريال مدريد": 8633,
    "يوفنتوس": 9885, "إنتر": 8636, "ميلان": 8564,
    # national teams
    "السعودية": 7795, "البرازيل": 8256, "الأرجنتين": 6706,
    "فرنسا": 6723, "إنجلترا": 8491, "إسبانيا": 6720, "ألمانيا": 8570,
    "البرتغال": 8361, "إيطاليا": 8204, "هولندا": 6708, "بلجيكا": 8263,
    "كرواتيا": 10155,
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
    "AFC Champions League Elite Qualification": "تصفيات دوري أبطال آسيا",
    "World Cup": "كأس العالم", "FIFA World Cup": "كأس العالم",
    "World Cup Qualification AFC": "تصفيات كأس العالم - آسيا",
    "World Cup Qualification UEFA": "تصفيات كأس العالم - أوروبا",
    "World Cup Qualification CONMEBOL": "تصفيات كأس العالم - أمريكا الجنوبية",
    "Friendlies": "ودية دولية", "International Friendlies": "ودية دولية",
    "UEFA Nations League A": "دوري الأمم الأوروبية", "Nations League": "دوري الأمم الأوروبية",
    "UEFA Nations League": "دوري الأمم الأوروبية",
    "UEFA Nations League A Championship Playoff": "دوري الأمم الأوروبية - الأدوار الإقصائية",
    "EURO": "كأس أمم أوروبا", "Euro": "كأس أمم أوروبا",
    "EURO Qualification": "تصفيات كأس أمم أوروبا", "Euro Qualification": "تصفيات كأس أمم أوروبا",
    "Copa America": "كوبا أمريكا", "AFC Asian Cup": "كأس آسيا", "Asian Cup": "كأس آسيا",
    "Gulf Cup": "كأس الخليج", "Arabian Gulf Cup": "كأس الخليج",
    "FIFA Arab Cup": "كأس العرب", "Arab Cup": "كأس العرب", "Finalissima": "الفيناليسيما",
}

# Level 1: default broadcaster in Saudi Arabia by competition (verified Dec 2026)
NET = [
    ("Saudi Pro League", "ثمانية"), ("King's Cup", "ثمانية"), ("Saudi Super Cup", "ثمانية"),
    ("Premier League", "beIN SPORTS"), ("FA Cup", "beIN SPORTS"), ("EFL Cup", "beIN SPORTS"),
    ("Community Shield", "beIN SPORTS"), ("LaLiga", "beIN SPORTS"),
    ("Champions League", "beIN SPORTS"), ("Europa League", "beIN SPORTS"),
    ("Conference League", "beIN SPORTS"), ("Serie A", "STARZPLAY"),
]
def network(comp):
    if comp.startswith("AFC"):
        return ""
    for k, v in NET:
        if comp.startswith(k):
            return v
    return ""

# Level 2: exact channel from yallakora match center (Cairo time)
ALIASES = {
    "الاتحاد": ["الاتحاد", "اتحاد جده"], "مان سيتي": ["مانشستر سيتي"],
    "آرسنال": ["ارسنال"], "ليفربول": ["ليفربول"], "تشيلسي": ["تشيلسي"],
    "مان يونايتد": ["مانشستر يونايتد"], "توتنهام": ["توتنهام"], "برشلونه": ["برشلونه"],
    "برشلونة": ["برشلونه"], "يوفنتوس": ["يوفنتوس"], "ريال مدريد": ["ريال مدريد"], "إنتر": ["انتر"], "ميلان": ["ميلان"],
    "السعودية": ["السعوديه", "المنتخب السعودي"], "البرازيل": ["البرازيل"],
    "الأرجنتين": ["الارجنتين"], "فرنسا": ["فرنسا"], "إنجلترا": ["انجلترا"],
    "إسبانيا": ["اسبانيا"], "ألمانيا": ["المانيا"], "البرتغال": ["البرتغال"],
    "إيطاليا": ["ايطاليا"], "هولندا": ["هولندا"], "بلجيكا": ["بلجيكا"], "كرواتيا": ["كرواتيا"],
}
def norm(t):
    t = re.sub(r"[\u064B-\u0652\u0640]", "", t or "")
    t = re.sub("[أإآ]", "ا", t).replace("ة", "ه").replace("ى", "ي")
    return " ".join(t.split())
def team_match(name, team):
    n = norm(name)
    for a in ALIASES.get(team, []):
        if n == a:
            return True
        toks = n.split()
        if a in toks or n.startswith(a + " "):
            if a == "ميلان" and "انتر" in n:
                continue
            if a == "الاتحاد" and n != "الاتحاد" and "جده" not in n:
                continue
            return True
    return False

_yk_cache = {}
def yallakora(day):
    if day in _yk_cache:
        return _yk_cache[day]
    rows = []
    try:
        html = fetch("https://www.yallakora.com/match-center/?date=" + day.strftime("%m/%d/%Y"))
        for blk in re.split(r'class="item [^"]*liItem', html)[1:]:
            ch = re.search(r'class="channel[^"]*">\s*([^<]*?)\s*<', blk)
            names = re.findall(r'class="teams team[AB]">.*?<p>\s*([^<]*?)\s*</p>', blk, re.S)
            tm = re.search(r'class="time">\s*(\d{1,2}:\d{2})', blk)
            if len(names) == 2 and tm:
                rows.append((names[0], names[1], tm.group(1), (ch.group(1) if ch else "").strip()))
    except Exception as e:
        print("yallakora failed", day, e)
    _yk_cache[day] = rows
    return rows

_ko_cache = {}
def kooora(day):
    if day in _ko_cache:
        return _ko_cache[day]
    rows = []
    try:
        html = fetch("https://www.kooora.com/%D9%83%D8%B1%D8%A9-%D8%A7%D9%84%D9%82%D8%AF%D9%85/"
                     "%D9%85%D9%88%D8%A7%D8%B9%D9%8A%D8%AF-%D8%A7%D9%84%D9%85%D8%A8%D8%A7%D8%B1%D9%8A%D8%A7%D8%AA/"
                     + day.isoformat())
        for blk in html.split('class="fco-match-list-item')[1:]:
            names = re.findall(r'fco-team-name fco-full-name">([^<]*)<', blk)
            tm = re.search(r'dateTime="(\d{4}-\d\d-\d\dT\d\d:\d\d)', blk)
            tvs = re.findall(r'fco-tv-channel__name">([^<]*)<', blk)
            if len(names) >= 2 and tm and tvs:
                rows.append((names[0], names[1], datetime.datetime.strptime(tm.group(1), "%Y-%m-%dT%H:%M"),
                             " / ".join(dict.fromkeys(t.strip() for t in tvs))))
    except Exception as e:
        print("kooora failed", day, e)
    _ko_cache[day] = rows
    return rows

ARAB = re.compile(r"mena|thmanyah|ثمانية|ssc|starz|شاهد|shahid|stc|\btod\b|mbc|abu dhabi|ad sport|^bein sports \d", re.I)
def arab_channels(ch):
    keep = []
    for c in ch.split(" / "):
        c = c.strip()
        if not ARAB.search(c) or "connect" in c.lower():
            continue
        c = re.sub(r"(?i)bein sports mena (\d+)", r"beIN SPORTS \1", c).replace("Thmanyah", "ثمانية")
        c = re.sub(r"(?i)^starz ?play( app)?$", "STARZPLAY", c)
        if c not in keep:
            keep.append(c)
    return " / ".join(keep[:3])

def find_channel(team, start_utc):
    days = {(start_utc + datetime.timedelta(hours=3)).date(), start_utc.date()}
    for day in days:
        for a, b, st, ch in kooora(day):
            if abs((st - start_utc).total_seconds()) <= 900 and (team_match(a, team) or team_match(b, team)):
                return arab_channels(ch)
    for off in (2, 3):  # Cairo winter / summer time
        local = start_utc + datetime.timedelta(hours=off)
        for a, b, tm, ch in yallakora(local.date()):
            if not ch or not (team_match(a, team) or team_match(b, team)):
                continue
            h, m = map(int, tm.split(":"))
            if abs((local.hour * 60 + local.minute) - (h * 60 + m)) <= 20:
                return arab_channels(ch) or ch
    return ""

URL = "https://pub.fotmob.com/prod/pub/api/v2/calendar/team/{}.ics"

# ---------------- Arabic team names ----------------
NAMES_AR = {
    # Saudi
    "Al Ittihad": "الاتحاد", "Al-Ittihad": "الاتحاد", "Al Hilal": "الهلال", "Al Nassr": "النصر", "Al Ahly": "الأهلي المصري", "Al Ain": "العين", "Al Sadd": "السد", "Al Gharafa": "الغرافة", "Al Wasl": "الوصل", "Shabab Al Ahli": "شباب الأهلي", "Al Wahda": "الوحدة الإماراتي", "Al Duhail": "الدحيل", "Al Rayyan": "الريان", "Al Shamal": "الشمال", "Sharjah": "الشارقة", "Al Shorta": "الشرطة", "Al Jazira": "الجزيرة",
    "Al Ahli": "الأهلي", "Al-Ahli": "الأهلي", "Al Ahli Jeddah": "الأهلي", "Al Shabab": "الشباب", "Al Qadsiah": "القادسية",
    "Al Qadisiyah": "القادسية", "Al Taawoun": "التعاون", "Al Ettifaq": "الاتفاق", "Al Fateh": "الفتح",
    "Al Fayha": "الفيحاء", "Al Feiha": "الفيحاء", "Al Khaleej": "الخليج", "Al Riyadh": "الرياض",
    "Al Okhdood": "الأخدود", "Al Akhdoud": "الأخدود", "Al Kholood": "الخلود", "Al Hazem": "الحزم",
    "Al Hazm": "الحزم", "Damac": "ضمك", "Dhamk": "ضمك", "Neom": "نيوم", "NEOM": "نيوم", "Al Najma": "النجمة",
    "Al Wehda": "الوحدة", "Al Raed": "الرائد", "Abha": "أبها", "Al Orobah": "العروبة", "Al Tai": "الطائي",
    "Al Batin": "الباطن", "Al Jabalain": "الجبلين", "Al Zulfi": "الزلفي", "Al Diriyah": "الدرعية",
    "Al Ula": "العلا", "Al Arabi": "العربي", "Al Jandal": "الجندل", "Al Bukiryah": "البكيرية", "Al Adalah": "العدالة",
    "Jeddah": "جدة", "Al Faisaly": "الفيصلي", "Ohod": "أحد", "Al Ain": "العين",
    # England
    "Manchester City": "مانشستر سيتي", "Arsenal": "آرسنال", "Liverpool": "ليفربول", "Chelsea": "تشيلسي",
    "Manchester United": "مانشستر يونايتد", "Tottenham Hotspur": "توتنهام", "Tottenham": "توتنهام",
    "Newcastle United": "نيوكاسل", "Aston Villa": "أستون فيلا", "Brighton & Hove Albion": "برايتون",
    "West Ham United": "وست هام", "Everton": "إيفرتون", "Fulham": "فولهام", "Brentford": "برينتفورد",
    "Crystal Palace": "كريستال بالاس", "Wolverhampton Wanderers": "وولفرهامبتون", "Bournemouth": "بورنموث",
    "AFC Bournemouth": "بورنموث", "Nottingham Forest": "نوتنغهام فورست", "Leeds United": "ليدز يونايتد",
    "Burnley": "بيرنلي", "Sunderland": "سندرلاند", "Leicester City": "ليستر سيتي", "Southampton": "ساوثهامبتون",
    "Ipswich Town": "إيبسويتش", "Hull City": "هال سيتي", "Sheffield United": "شيفيلد يونايتد",
    "Norwich City": "نوريتش", "Watford": "واتفورد", "Middlesbrough": "ميدلزبره", "Coventry City": "كوفنتري",
    "West Bromwich Albion": "وست بروميتش",
    # Spain
    "Barcelona": "برشلونة", "Real Madrid": "ريال مدريد", "Atletico Madrid": "أتلتيكو مدريد",
    "Atlético Madrid": "أتلتيكو مدريد", "Sevilla": "إشبيلية", "Real Sociedad": "ريال سوسيداد",
    "Real Betis": "ريال بيتيس", "Villarreal": "فياريال", "Athletic Club": "أتلتيك بيلباو", "Valencia": "فالنسيا",
    "Celta Vigo": "سيلتا فيغو", "Getafe": "خيتافي", "Osasuna": "أوساسونا", "Girona": "جيرونا",
    "Mallorca": "مايوركا", "Rayo Vallecano": "رايو فاليكانو", "Alavés": "ألافيس", "Alaves": "ألافيس",
    "Espanyol": "إسبانيول", "Elche": "إلتشي", "Levante": "ليفانتي", "Real Oviedo": "ريال أوفييدو",
    "Las Palmas": "لاس بالماس", "Leganés": "ليغانيس", "Real Valladolid": "بلد الوليد",
    # Italy
    "Juventus": "يوفنتوس", "Inter": "إنتر", "Milan": "ميلان", "AC Milan": "ميلان", "Napoli": "نابولي",
    "Roma": "روما", "Lazio": "لاتسيو", "Atalanta": "أتالانتا", "Fiorentina": "فيورنتينا", "Bologna": "بولونيا",
    "Torino": "تورينو", "Como": "كومو", "Udinese": "أودينيزي", "Genoa": "جنوى", "Cagliari": "كالياري",
    "Lecce": "ليتشي", "Parma": "بارما", "Verona": "فيرونا", "Hellas Verona": "فيرونا", "Sassuolo": "ساسولو",
    "Cremonese": "كريمونيزي", "Pisa": "بيزا", "Empoli": "إمبولي", "Monza": "مونزا", "Venezia": "فينيسيا",
    # others
    "Bayern München": "بايرن ميونخ", "Bayern Munich": "بايرن ميونخ", "Borussia Dortmund": "بوروسيا دورتموند",
    "Bayer Leverkusen": "باير ليفركوزن", "RB Leipzig": "لايبزيغ", "Paris Saint-Germain": "باريس سان جيرمان",
    "PSG": "باريس سان جيرمان", "Marseille": "مارسيليا", "Monaco": "موناكو", "Benfica": "بنفيكا",
    "FC Porto": "بورتو", "Porto": "بورتو", "Sporting CP": "سبورتينغ لشبونة", "Ajax": "أياكس", "PSV": "آيندهوفن",
    "PSV Eindhoven": "آيندهوفن", "Feyenoord": "فينورد", "Celtic": "سيلتيك", "Galatasaray": "غلطة سراي",
    "Fenerbahce": "فنربخشة", "Fenerbahçe": "فنربخشة", "Club Brugge": "كلوب بروج",
    "AEK Athens": "أيك أثينا", "AZ Alkmaar": "ألكمار", "Ararat Armenia": "أرارات أرمينيا", "Auckland FC": "أوكلاند",
    "Basel": "بازل", "Benin": "بنين", "Birmingham City": "برمنغهام سيتي", "Bradford City": "برادفورد سيتي",
    "Burkina Faso": "بوركينا فاسو", "Charlton Athletic": "تشارلتون", "Curacao": "كوراساو", "DR Congo": "الكونغو الديمقراطية",
    "Deportivo A Coruña": "ديبورتيفو لاكورونيا", "Deportivo Alavés": "ألافيس", "Exeter City": "إكستر سيتي",
    "Fleetwood Town": "فليتوود تاون", "Hoffenheim": "هوفنهايم", "Honduras": "هندوراس", "India": "الهند",
    "Johor Darul Ta'zim": "جوهور دار التعظيم", "K-League All Stars": "نجوم الدوري الكوري", "Karlsruher SC": "كارلسروه",
    "LASK": "لاسك لينز", "Lens": "لانس", "Levski Sofia": "ليفسكي صوفيا", "Lille": "ليل", "Luton Town": "لوتون تاون",
    "Mansfield Town": "مانسفيلد تاون", "Mauritania": "موريتانيا", "Milton Keynes Dons": "ميلتون كينز دونز",
    "NEC Nijmegen": "نيميغن", "Nice": "نيس", "Olympiacos": "أولمبياكوس", "Omonia Nicosia": "أومونيا نيقوسيا",
    "Palermo": "باليرمو", "Puerto Rico": "بورتوريكو", "Racing Santander": "راسينغ سانتاندير", "Real Zaragoza": "ريال سرقسطة",
    "Rennes": "رين", "Roma/Hellas Verona": "روما/فيرونا", "Rosenborg": "روزنبورغ", "Sabah FK": "صباح",
    "Salzburg": "سالزبورغ", "Red Bull Salzburg": "سالزبورغ", "Shakhtar Donetsk": "شاختار دونيتسك", "Singapore": "سنغافورة",
    "Slavia Prague": "سلافيا براغ", "Slovan Bratislava": "سلوفان براتيسلافا", "Sporting Gijón": "سبورتينغ خيخون",
    "Standard Liège": "ستاندار لييج", "Sydney FC": "سيدني", "Turkiye": "تركيا", "VfB Stuttgart": "شتوتغارت",
    "Western Sydney Wanderers": "ويسترن سيدني", "Wrexham": "ريكسهام", "Zambia": "زامبيا",
    "Lyon": "ليون", "Olympique Lyonnais": "ليون", "Eintracht Frankfurt": "آينتراخت فرانكفورت", "Stuttgart": "شتوتغارت",
    "Wolfsburg": "فولفسبورغ", "Union Berlin": "يونيون برلين", "Freiburg": "فرايبورغ", "Mainz": "ماينز",
    "Borussia Mönchengladbach": "مونشنغلادباخ", "Werder Bremen": "فيردر بريمن", "Young Boys": "يونغ بويز",
    "Dinamo Zagreb": "دينامو زغرب", "Red Star Belgrade": "النجم الأحمر", "Crvena Zvezda": "النجم الأحمر",
    "Copenhagen": "كوبنهاغن", "FC Copenhagen": "كوبنهاغن", "Sparta Prague": "سبارتا براغ", "Bodø/Glimt": "بودو غليمت",
    "Union St.-Gilloise": "يونيون سان جيلواز", "Qarabag": "قره باغ", "Qarabağ": "قره باغ", "Kairat": "كايرات",
    "Pafos": "بافوس", "Athletic Bilbao": "أتلتيك بيلباو", "Braga": "براغا", "Sturm Graz": "شتورم غراتس",
    "Stoke City": "ستوك سيتي", "Preston North End": "بريستون", "Swansea City": "سوانزي", "Cardiff City": "كارديف",
    "Bristol City": "بريستول سيتي", "Blackburn Rovers": "بلاكبيرن", "Derby County": "ديربي كاونتي", "Millwall": "ميلوول",
    "Queens Park Rangers": "كوينز بارك رينجرز", "Portsmouth": "بورتسموث", "Oxford United": "أكسفورد يونايتد",
    "Plymouth Argyle": "بليموث", "Sheffield Wednesday": "شيفيلد وينزداي", "Wycombe Wanderers": "ويكومب",
    "Doncaster Rovers": "دونكاستر", "Salford City": "سالفورد سيتي", "Grimsby Town": "غريمسبي",
    "Rangers": "رينجرز", "Europa": "سي إي يوروبا", "CE Europa": "سي إي يوروبا", "Napoli ": "نابولي",
    # national teams
    "Saudi Arabia": "السعودية", "Brazil": "البرازيل", "Argentina": "الأرجنتين", "France": "فرنسا",
    "England": "إنجلترا", "Spain": "إسبانيا", "Germany": "ألمانيا", "Portugal": "البرتغال", "Italy": "إيطاليا",
    "Netherlands": "هولندا", "Belgium": "بلجيكا", "Croatia": "كرواتيا", "Morocco": "المغرب", "Egypt": "مصر",
    "Qatar": "قطر", "Japan": "اليابان", "South Korea": "كوريا الجنوبية", "Korea Republic": "كوريا الجنوبية",
    "Australia": "أستراليا", "Iran": "إيران", "Iraq": "العراق", "Jordan": "الأردن", "United Arab Emirates": "الإمارات",
    "UAE": "الإمارات", "Oman": "عمان", "Kuwait": "الكويت", "Bahrain": "البحرين", "Yemen": "اليمن",
    "Palestine": "فلسطين", "Syria": "سوريا", "Lebanon": "لبنان", "Algeria": "الجزائر", "Tunisia": "تونس",
    "USA": "أمريكا", "United States": "أمريكا", "Mexico": "المكسيك", "Canada": "كندا", "Uruguay": "الأوروغواي",
    "Colombia": "كولومبيا", "Chile": "تشيلي", "Peru": "بيرو", "Ecuador": "الإكوادور", "Paraguay": "باراغواي",
    "Bolivia": "بوليفيا", "Venezuela": "فنزويلا", "Switzerland": "سويسرا", "Austria": "النمسا", "Denmark": "الدنمارك",
    "Poland": "بولندا", "Scotland": "اسكتلندا", "Wales": "ويلز", "Norway": "النرويج", "Sweden": "السويد",
    "Serbia": "صربيا", "Turkey": "تركيا", "Türkiye": "تركيا", "Ukraine": "أوكرانيا", "Czechia": "التشيك",
    "Hungary": "المجر", "Greece": "اليونان", "Senegal": "السنغال", "Nigeria": "نيجيريا", "Ghana": "غانا",
    "Cameroon": "الكاميرون", "Ivory Coast": "كوت ديفوار", "Uzbekistan": "أوزبكستان", "China": "الصين",
    "Indonesia": "إندونيسيا", "Slovenia": "سلوفينيا", "Slovakia": "سلوفاكيا", "Ireland": "أيرلندا",
    "Northern Ireland": "أيرلندا الشمالية", "Iceland": "آيسلندا", "Finland": "فنلندا", "Romania": "رومانيا",
    "Bosnia and Herzegovina": "البوسنة والهرسك", "Albania": "ألبانيا", "Georgia": "جورجيا", "Israel": "إسرائيل",
    "Kosovo": "كوسوفو", "Montenegro": "الجبل الأسود", "Luxembourg": "لوكسمبورغ", "Liechtenstein": "ليختنشتاين",
    "Gibraltar": "جبل طارق", "Malta": "مالطا", "Cyprus": "قبرص", "Estonia": "إستونيا", "Latvia": "لاتفيا",
    "Lithuania": "ليتوانيا", "Belarus": "بيلاروسيا", "Moldova": "مولدوفا", "Armenia": "أرمينيا",
    "Azerbaijan": "أذربيجان", "Kazakhstan": "كازاخستان", "Faroe Islands": "جزر فارو", "Andorra": "أندورا",
    "San Marino": "سان مارينو", "North Macedonia": "مقدونيا الشمالية", "Bulgaria": "بلغاريا",
    "South Africa": "جنوب أفريقيا", "New Zealand": "نيوزيلندا", "Haiti": "هايتي", "Curaçao": "كوراساو",
    "Cape Verde": "الرأس الأخضر", "Panama": "بنما", "Jamaica": "جامايكا", "Costa Rica": "كوستاريكا",
}
NAMES_CACHE = "names_ar.json"
try:
    NAMES_CACHE_D = json.load(open(NAMES_CACHE, encoding="utf-8"))
except Exception:
    NAMES_CACHE_D = {}
_lookups = [0]

def _wd(params):
    url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(dict(params, format="json"))
    req = urllib.request.Request(url, headers={"User-Agent": "Mo7tas-football-calendar/1.0 (github.com/Mo7tas)"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())

def _clean_ar(label):
    label = re.sub(r"\s*\(.*?\)", "", label)
    label = re.sub(r"\s*(لكرة القدم|لكره القدم)\s*$", "", label)
    label = re.sub(r"^(نادي|منتخب)\s+", "", label)
    return label.strip()

def wikidata_ar(name, national):
    if _lookups[0] >= 250:
        return None
    _lookups[0] += 1
    cls = "Q6979593" if national else "Q476028"   # national football team / association football club
    res = _wd({"action": "query", "list": "search", "srlimit": 5, "srnamespace": 0,
               "srsearch": f'{name} haswbstatement:P31={cls}'})
    cands = [h["title"] for h in res.get("query", {}).get("search", [])]
    if not cands:
        return None
    ents = _wd({"action": "wbgetentities", "ids": "|".join(cands), "props": "labels|descriptions",
                "languages": "ar|en"})["entities"]
    for i in cands:
        e = ents.get(i, {})
        d = e.get("descriptions", {}).get("en", {}).get("value", "") + e.get("labels", {}).get("en", {}).get("value", "")
        if re.search(r"women|under-\d|U-?\d\d|youth|reserve|futsal|beach|\bII\b|\bB\b", d, re.I):
            continue
        lab = e.get("labels", {}).get("ar", {}).get("value")
        if lab:
            return _clean_ar(lab)
    return None

def _variants(name):
    v = [name]
    n2 = re.sub(r"^(FC|AFC|SC|CF|AC|SSC|US|AS)\s+|\s+(FC|AFC|SC|CF|FK|SK|FF|SFC|Club)$", "", name).strip()
    v += [n2, n2.replace("-", " "), name.replace("-", " ")]
    return [x for i, x in enumerate(v) if x and x not in v[:i]]

def team_ar(name, national):
    name = name.strip()
    for v in _variants(name):
        if v in NAMES_AR:
            return NAMES_AR[v]
    if NAMES_CACHE_D.get(name):
        return NAMES_CACHE_D[name]
    try:
        ar = wikidata_ar(_variants(name)[1] if len(_variants(name)) > 1 else name, national)
    except Exception as e:
        print("wikidata failed", name, e)
        return name
    NAMES_CACHE_D[name] = ar or ""
    return ar or name

NATIONAL_IDS = {7795, 8256, 6706, 6723, 8491, 6720, 8570, 8361, 8204, 6708, 8263, 10155}
_untranslated = set()

_LEAD = re.compile(r"^([^\w]*)(.*)$", re.U)

def arabize_summary(ev, national):
    def rep(mm):
        body = mm.group(1)
        m2 = re.match(r"^(.+?)\s+-\s+(.+?)(\s*\(\d+-\d+\))?\s*$", body)
        if not m2:
            return mm.group(0)
        sides = []
        for side in (m2.group(1), m2.group(2)):
            pre, nm = _LEAD.match(side).groups()
            nm = nm.strip()
            ar = team_ar(nm, national)
            if ar == nm:
                _untranslated.add(nm)
            sides.append(pre + ar)
        score = (m2.group(3) or "").strip()
        return "SUMMARY:" + sides[0] + " - " + sides[1] + (" " + score if score else "")
    return re.sub(r"^SUMMARY:(.*?)$", rep, ev, count=1, flags=re.M)


def fetch(url):
    try:
        return _fetch(url)
    except Exception:
        import time; time.sleep(10)
        return _fetch(url)

def _fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")

def unfold(text):
    return re.sub(r"\r?\n[ \t]", "", text).replace("\r\n", "\n")

def field(ev, name):
    m = re.search(r"^" + name + r"(?:;[^:\n]*)?:(.*)$", ev, re.M)
    return m.group(1).strip() if m else ""

events, seen, report = [], set(), []
CH = {}  # exact channels found earlier, recovered from the previous matches.ics
if os.path.exists("matches.ics"):
    for old in re.findall(r"BEGIN:VEVENT.*?END:VEVENT", open("matches.ics", encoding="utf-8").read(), re.S):
        mid = re.search(r"/match/(\d+)", old)
        tv = re.search(r"📺 ([^|\r\n]*\d)\s*$", field(unfold(old), "LOCATION")) or \
             re.search(r"📺 ([^|\r\n]*\d)\s*$", field(unfold(old), "SUMMARY"))
        if mid and tv:
            CH[mid.group(1)] = arab_channels(tv.group(1).strip()) or tv.group(1).strip()
now_utc = datetime.datetime.utcnow()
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
        try:
            st = datetime.datetime.strptime(start[:15], "%Y%m%dT%H%M%S")
        except ValueError:
            st = None
        if st and now_utc - datetime.timedelta(hours=3) <= st <= now_utc + datetime.timedelta(days=3):
            got = find_channel(team, st)
            if got:
                CH[key] = got
        tv = CH.get(key) or network(comp)
        ev = arabize_summary(ev, tid in NATIONAL_IDS)
        if comp:
            ar = COMP_AR.get(comp)
            if ar is None:  # e.g. "World Cup Grp. H", "UEFA Nations League A Grp. 1"
                base = max((k for k in COMP_AR if comp.startswith(k)), key=len, default=None)
                ar = COMP_AR[base] if base else comp
            ev = re.sub(r"^(SUMMARY:.*)$", lambda mm: mm.group(1) + " | " + ar, ev, count=1, flags=re.M)
        if tv:  # channel goes in the small line under the title (location), not the title
            loc = "📺 " + tv.replace(",", "\\,").replace(";", "\\;")
            if re.search(r"^LOCATION[^:]*:", ev, re.M):
                ev = re.sub(r"^LOCATION[^:]*:.*$", lambda mm: "LOCATION:" + loc, ev, count=1, flags=re.M)
            else:
                ev = ev.replace("\nEND:VEVENT", "\nLOCATION:" + loc + "\nEND:VEVENT")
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
json.dump(NAMES_CACHE_D, open(NAMES_CACHE, "w", encoding="utf-8"), ensure_ascii=False, indent=0, sort_keys=True)
open("report.txt", "w", encoding="utf-8").write(f"updated {now}\ntotal {len(events)}\n\n" + "\n\n".join(report) + "\n\nUNTRANSLATED: " + ", ".join(sorted(_untranslated)) + "\n\nCHANNELS: " + json.dumps(CH, ensure_ascii=False) + "\n\nSAMPLE:\n" + (events[-1][1] if events else ""))
print(f"OK {len(events)} matches")

# ---------------- Anime episodes calendar (anime.ics) ----------------
ANIME = {21: "One Piece", 195604: "Black Clover 2nd Season"}   # AniList media IDs → title as on MyAnimeList
ANILIST_USER = "Mo7tas"                          # shows in his AniList "Watching" list are added too

def anilist(query, variables=None):
    req = urllib.request.Request("https://graphql.anilist.co",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())["data"]

try:
    ids = dict(ANIME)
    try:
        lists = anilist('query($u:String){MediaListCollection(userName:$u,type:ANIME,status:CURRENT){lists{entries{media{id title{english romaji}}}}}}',
                        {"u": ANILIST_USER})["MediaListCollection"]["lists"]
        for l in lists:
            for e in l["entries"]:
                m = e["media"]
                ids.setdefault(m["id"], m["title"]["romaji"] or m["title"]["english"])  # romaji = MAL style
    except Exception as e:
        print("anilist list failed", e)
    since = int((datetime.datetime.utcnow() - datetime.timedelta(days=30)).replace(tzinfo=datetime.timezone.utc).timestamp())
    nodes = []
    for page in range(1, 4):
        d = anilist('query($ids:[Int],$t:Int,$p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} airingSchedules(mediaId_in:$ids,airingAt_greater:$t,sort:TIME){id episode airingAt mediaId media{episodes siteUrl}}}}',
                    {"ids": list(ids), "t": since, "p": page})["Page"]
        nodes += d["airingSchedules"]
        if not d["pageInfo"]["hasNextPage"]:
            break
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Mo7tas//anime//AR", "CALSCALE:GREGORIAN",
           "METHOD:PUBLISH", "X-WR-CALNAME:📺 الأنمي", "X-WR-TIMEZONE:Asia/Riyadh",
           "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
    stamp = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    for n in nodes:
        st = datetime.datetime.utcfromtimestamp(n["airingAt"])
        last = n["media"].get("episodes")
        title = f"📺 {ids[n['mediaId']]} - الحلقة {n['episode']}" + (" (الأخيرة)" if last and n["episode"] == last else "")
        out += ["BEGIN:VEVENT", f"UID:anilist-{n['id']}@mo7tas", f"DTSTAMP:{stamp}",
                "DTSTART:" + st.strftime("%Y%m%dT%H%M%SZ"),
                "DTEND:" + (st + datetime.timedelta(minutes=25)).strftime("%Y%m%dT%H%M%SZ"),
                "SUMMARY:" + title, "URL:" + (n["media"].get("siteUrl") or ""), "TRANSP:TRANSPARENT", "END:VEVENT"]
    out.append("END:VCALENDAR")
    open("anime.ics", "w", encoding="utf-8", newline="\r\n").write("\n".join(out) + "\n")
    print(f"anime OK {len(nodes)} episodes, shows: {ids}")
except Exception as e:
    print("anime failed", e)

# ---------------- Prayer times calendar (prayer.ics) — Jeddah, Umm al-Qura ----------------
try:
    PRAYERS = [("Fajr", "الفجر"), ("Dhuhr", "الظهر"), ("Asr", "العصر"),
               ("Maghrib", "المغرب"), ("Isha", "العشاء")]
    today = datetime.datetime.utcnow() + datetime.timedelta(hours=3)
    months = []
    y, m = today.year, today.month
    for _ in range(3):
        months.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    days = []
    for y, m in months:
        url = (f"https://api.aladhan.com/v1/calendarByCity/{y}/{m}"
               "?city=Jeddah&country=Saudi%20Arabia&method=4")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            days += json.loads(r.read().decode())["data"]
    pl = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Mo7tas//prayer//AR", "CALSCALE:GREGORIAN",
          "METHOD:PUBLISH", "X-WR-CALNAME:🕌 أوقات الصلاة", "X-WR-TIMEZONE:Asia/Riyadh",
          "REFRESH-INTERVAL;VALUE=DURATION:P1D", "X-PUBLISHED-TTL:P1D"]
    n = 0
    for d in days:
        g = datetime.datetime.strptime(d["date"]["gregorian"]["date"], "%d-%m-%Y")
        if g.date() < today.date() - datetime.timedelta(days=1):
            continue
        for key, ar in PRAYERS:
            hh, mm = re.match(r"(\d+):(\d+)", d["timings"][key]).groups()
            local = g.replace(hour=int(hh), minute=int(mm))
            utc = local - datetime.timedelta(hours=3)
            name = "الجمعة" if key == "Dhuhr" and g.weekday() == 4 else ar
            dur = 10 if key == "Sunrise" else 20
            pl += ["BEGIN:VEVENT", f"UID:prayer-{g:%Y%m%d}-{key}@mo7tas",
                   f"DTSTAMP:{datetime.datetime.utcnow():%Y%m%dT%H%M%SZ}",
                   f"DTSTART:{utc:%Y%m%dT%H%M00Z}",
                   f"DTEND:{utc + datetime.timedelta(minutes=dur):%Y%m%dT%H%M00Z}",
                   f"SUMMARY:🕌 {name}", "LOCATION:جدة", "TRANSP:TRANSPARENT",
                   "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{name} بعد ٥ دقائق", "TRIGGER:-PT5M", "END:VALARM",
                   "END:VEVENT"]
            n += 1
    pl.append("END:VCALENDAR")
    if n:
        open("prayer.ics", "w", encoding="utf-8", newline="\r\n").write("\n".join(pl) + "\n")
    print(f"prayer OK {n}")
except Exception as e:
    print("prayer failed", e)
