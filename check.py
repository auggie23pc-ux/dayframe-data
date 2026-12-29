#!/usr/bin/env python3
"""Checks the data before the app downloads it. `python3 check.py` looks at the files, `--links` also at every link and photo.
An error stops the update. A warning is only shown."""
import datetime, json, math, pathlib, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).parent
errors, warnings = [], []
def bad(text): errors.append(text)
def note(text): warnings.append(text)

file = json.loads((HERE / "cities.json").read_text())
names = file["text"]["zh-Hant"]
seen, links, photos = {}, {}, {}
KINDS, ROLES = {"photo", "sight", "food", "cafe", "shop"}, {"single", "day", "long", "airport", "bus"}
CJK = lambda s: any("\u4e00" <= c <= "\u9fff" for c in s)

def km(a, b, c, d):
    x = math.radians(d - b) * math.cos(math.radians(a)); y = math.radians(c - a)
    return 6371 * math.hypot(x, y)

def slots(place, day):
    """The hours of a place on a date. None: always open. The same steps as Place.intervals in the app."""
    if "rules" not in place: return None
    if day.strftime("%m-%d") in place["closed"]: return []
    for r in place["rules"]:
        if r.get("months") and day.month not in r["months"]: continue
        if r.get("until") and str(day) > r["until"]: continue
        if r.get("on") and str(day) != r["on"]: continue
        return r["week"][(day.weekday() + 1) % 7]
    return []

for city in file["cities"]:
    c = city["id"]
    for key in ("name", "country", "lat", "lon", "timeZone", "currency", "prices", "fares", "starts", "stations", "taxi", "tickets"):
        if key not in city: bad(f"{c}: {key} is missing in cities.json")
    if any(len(f) < 4 for f in city["fares"].values()): bad(f"{c}: a year of fares has fewer than four numbers")
    if city["tickets"]["style"] not in ("tap", "pass", "none"): bad(f"{c}: unknown ticket style")
    for o in city["tickets"]["options"]:
        if o["role"] not in ROLES or not set(o.get("args", [])) <= ROLES or o["note"].count("%@") != len(o.get("args", [])): bad(f"{c}: ticket {o['name']} does not add up")
    for s in city["starts"] + city["stations"]:
        if km(city["lat"], city["lon"], s["lat"], s["lon"]) > 110: bad(f"{c}: {s.get('name') or s.get('id')} is too far away")
    if city.get("art"):
        for part in ("sky", "back", "tower", "flat"):
            if not (HERE / "art" / f"{c}-{part}.webp").exists(): bad(f"{c}: art/{c}-{part}.webp is missing")

    path = HERE / f"{c}.json"
    if not path.exists(): bad(f"{c}: no places file"); continue
    feed = json.loads(path.read_text())
    zh = feed["text"]["zh-Hant"]
    for p in feed["places"]:
        who = f"{c}/{p['id']}"
        if p["id"] in seen: bad(f"{who}: the id is taken by {seen[p['id']]}")
        seen[p["id"]] = c
        for key in ("name", "kind", "lat", "lon", "minutes", "why", "hoursText", "priceText", "sources", "closed", "night"):
            if key not in p: bad(f"{who}: {key} is missing")
        if p["kind"] not in KINDS: bad(f"{who}: unknown kind")
        if not 10 <= p["minutes"] <= 480: bad(f"{who}: {p['minutes']} minutes")
        if km(city["lat"], city["lon"], p["lat"], p["lon"]) > (130 if "trip" in p else 45): bad(f"{who}: is not in this city")
        for r in p.get("rules", []):
            if len(r["week"]) != 7: bad(f"{who}: a week needs seven days")
            for day in r["week"]:
                for a, b in day:
                    if not (0 <= a < b <= 1440 + 420): bad(f"{who}: opens {a}, closes {b}")
        if p.get("rules") and any(p["rules"][-1].get(k) for k in ("on", "until", "months")) and not p.get("ends") and not p.get("season"): note(f"{who}: the last rule does not cover the whole year")
        if p["kind"] in ("food", "cafe") and (p.get("meal") not in ("meal", "snack") or not p.get("cuisine") or not p.get("order")): bad(f"{who}: meal, cuisine or order is missing")
        # Step 2 of how places are chosen: RedNote, TikTok and Google reviews are all looked at. At least one of them, or a guide, must speak for the place.
        if p["kind"] in ("food", "cafe", "shop") and not (p.get("recs") or p.get("tiktok") or p.get("google") or p.get("michelin") or any(w in x["url"] for x in p["sources"] for w in ("xiaohongshu.", "rednote.", "tiktok."))): note(f"{who}: nobody on RedNote, TikTok or Google speaks for it yet")
        if p["kind"] == "shop" and not p.get("cuisine"): bad(f"{who}: what kind of shop is it")
        if p.get("michelin") not in (None, "bib", "1", "2", "3"): bad(f"{who}: unknown Michelin award")
        elif p.get("michelin") and not any("guide.michelin.com" in x["url"] for x in p["sources"]): bad(f"{who}: a Michelin award needs its page in the guide")
        if p.get("when") not in (None, "lunch", "dinner"): bad(f"{who}: unknown time for the meal")
        if "trip" in p and p.get("tag") != "Day trip": bad(f"{who}: a trip out of town needs the tag")
        if not CJK(zh["places"].get(p["id"], {}).get("why", "")): bad(f"{who}: no Chinese text")
        for s in p["sources"]: links.setdefault(s["url"], who)
        if p.get("officialURL"): links.setdefault(p["officialURL"], who)
        if p.get("photo"): photos.setdefault(p["photo"].replace("_", " "), who)
        else: note(f"{who}: no photo")
    for n in feed.get("news", []):
        if n["from"] > n["until"]: bad(f"{c}: news {n['id']} ends before it begins")
        links.setdefault(n["url"], f"{c}/news/{n['id']}")

    # The usual stay, and trips out of town for longer ones.
    stay = city.get("stay") or {}
    if not 1 <= stay.get("days", 0) <= 14 or stay.get("trips") != sorted(stay.get("trips") or [1, 0]): bad(f"{c}: the usual stay is missing")
    elif sum(1 for p in feed["places"] if p.get("trip")) < len(stay["trips"]): bad(f"{c}: fewer trips out of town than promised")

    # Is there enough to do and to eat on every day of the coming four months?
    today = datetime.date.today()
    for step in range(120):
        day = today + datetime.timedelta(step)
        alive = [p for p in feed["places"] if p.get("ends", "9999") >= str(day)]
        def open_at(kinds, a, b): return sum(1 for p in alive if p["kind"] in kinds and ((s := slots(p, day)) is None or any(x <= b and y >= a + 40 for x, y in s)))
        lunch, dinner, sights = open_at({"food"}, 720, 840), open_at({"food"}, 1140, 1230), open_at({"sight", "photo"}, 600, 1020)
        if min(lunch, dinner) < 2 or sights < 5: bad(f"{c}: {day} has {lunch} places for lunch, {dinner} for dinner, {sights} to see")

for city in file["cities"]:
    for url in (city.get("links") or {}).values(): links.setdefault(url, city["id"] + "/links")

AGENT = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}
def look(item):
    url, who = item
    try: urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=20).close()
    except urllib.error.HTTPError as e:
        if e.code in (404, 410): return f"{who}: {url} answers {e.code}"
    except Exception as e: return f"{who}: {url} {type(e).__name__} {getattr(e, 'reason', '')}"

if "--links" in sys.argv:
    # RedNote and TikTok turn robots away, so their answers mean nothing.
    todo = [(u, w) for u, w in links.items() if not any(h in u for h in ("rednote.com", "tiktok.com"))]
    with ThreadPoolExecutor(12) as pool: warnings += filter(None, pool.map(look, todo))
    titles = list(photos)
    for i in range(0, len(titles), 40):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "|".join("File:" + t for t in titles[i:i + 40])}).encode()
        pages = json.load(urllib.request.urlopen(urllib.request.Request("https://commons.wikimedia.org/w/api.php", q, {"User-Agent": "zipday-data check"}), timeout=30))["query"]["pages"]
        for page in pages.values():
            if "missing" in page: bad(f"{photos.get(page['title'][5:], '?')}: no photo called {page['title']}")

# GitHub shows ten notes at most, so all warnings go into one.
if warnings: print("::warning::" + "%0A".join(warnings))
for e in errors: print(f"::error::{e}")
print(f"{len(seen)} places, {len(errors)} errors, {len(warnings)} warnings")
sys.exit(bool(errors))
