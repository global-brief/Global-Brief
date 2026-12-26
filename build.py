"""Collects headlines from RSS feeds and writes site/index.html."""
import html, os, re, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

SITE_NAME = "Global Brief"
BBC = "https://feeds.bbci.co.uk/news/world/{}/rss.xml"
# Section -> [(source, feed address)]. Add or remove feeds here.
GUARDIAN = "https://www.theguardian.com/{}/rss"
FEEDS = {
    "World": [("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
              ("DW", "https://rss.dw.com/rdf/rss-en-world"),
              ("UN News", "https://news.un.org/feed/subscribe/en/news/all/rss.xml"),
              ("France 24", "https://www.france24.com/en/rss"),
              ("The Guardian", GUARDIAN.format("world")),
              ("NPR", "https://feeds.npr.org/1004/rss.xml"),
              ("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml")],
    "India": [("The Hindu", "https://www.thehindu.com/news/national/feeder/default.rss"),
              ("NDTV", "https://feeds.feedburner.com/ndtvnews-india-news")],
    "Asia": [("BBC", BBC.format("asia")), ("The Guardian", GUARDIAN.format("world/asia")),
             ("CNA", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=6511")],
    "Africa": [("BBC", BBC.format("africa")), ("The Guardian", GUARDIAN.format("world/africa")),
               ("Africanews", "https://www.africanews.com/feed/rss")],
    "Europe": [("BBC", BBC.format("europe")), ("The Guardian", GUARDIAN.format("world/europe-news"))],
    "Middle East": [("BBC", BBC.format("middle_east")), ("The Guardian", GUARDIAN.format("world/middleeast"))],
    "Americas": [("BBC", BBC.format("us_and_canada")), ("BBC", BBC.format("latin_america")),
                 ("The Guardian", GUARDIAN.format("world/americas"))],
}
IST = timezone(timedelta(hours=5, minutes=30))

def parse_date(text):
    try:
        d = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except (AttributeError, ValueError):
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def parse_feed(data, source):
    items = []
    for node in ET.fromstring(data).iter():
        if node.tag.split("}")[-1] != "item":
            continue
        f = {c.tag.split("}")[-1]: (c.text or "").strip() for c in node}
        title, link = f.get("title"), f.get("link", "")
        img = ""
        for c in node:
            tag, url = c.tag.split("}")[-1], c.get("url", "")
            photo = tag == "thumbnail" or (tag in ("content", "enclosure") and ("image" in c.get("type", "") + c.get("medium", "") or url.split("?")[0].endswith((".jpg", ".png")) or "guim.co.uk" in url))
            if photo and url.startswith("https://"):
                img = url
        text = " ".join(html.unescape(re.sub("<[^>]+>", " ", f.get("description", ""))).split())
        if len(text) > 110:
            text = text[:110].rsplit(" ", 1)[0] + "..."
        if title and link.startswith(("https://", "http://")):
            items.append((parse_date(f.get("pubDate") or f.get("date")), title, link, source, img, text))
    return items

def fetch(source, url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "WorldDesk/1.0"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return parse_feed(r.read(), source)
    except Exception as e:
        print(f"Skipped {source} ({url}): {e}")
        return []

# Rough continent outlines as longitude,latitude pairs
LAND = """-168,66 -130,70 -90,72 -60,60 -53,47 -75,35 -81,25 -97,27 -87,16 -78,8 -105,22 -124,40 -135,58
-78,8 -60,10 -35,-6 -40,-22 -58,-38 -68,-55 -75,-48 -70,-18 -81,-5
-52,60 -22,70 -30,83 -60,80
-17,15 -10,35 10,37 32,31 43,12 51,11 40,-5 35,-25 20,-35 12,-17 9,4 -8,4
-10,36 -10,44 -2,48 -5,58 10,58 20,70 60,69 100,77 180,68 160,60 140,50 122,38 121,28 108,18 103,2 97,17 88,22 80,8 72,20 57,25 43,13 35,30 28,37 12,45 0,39
114,-22 130,-12 142,-11 153,-28 146,-39 131,-32 115,-35"""

def inside(x, y, shape):
    hit = False
    for (x1, y1), (x2, y2) in zip(shape, shape[1:] + shape[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit

def world_map():
    shapes = [[tuple(map(float, p.split(","))) for p in line.split()] for line in LAND.splitlines()]
    dots = "".join(f"<circle cx='{x + 180}' cy='{85 - y}' r='1.1'/>"
                   for x in range(-180, 181, 3) for y in range(-57, 85, 3)
                   if any(inside(x, y, sh) for sh in shapes))
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 360 142' fill='white' fill-opacity='.28'>{dots}</svg>"
    return "data:image/svg+xml," + urllib.parse.quote(svg)

CSS = """
:root{--bg:#fff;--soft:#f4f4f5;--ink:#161616;--mute:#666;--red:#c81e2b;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--bg:#121212;--soft:#1e1e1e;--ink:#eee;--mute:#aaa;--red:#ff6b74}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:72rem;padding:0 1rem 3rem;background:var(--bg);color:var(--ink);font:.95rem/1.45 system-ui,sans-serif}
[hidden]{display:none!important} .chips{display:flex;flex-wrap:wrap;gap:.5rem;margin-bottom:1.2rem}
.chips a{padding:.35rem .9rem;border-radius:99px;background:var(--soft)} .chips a.on{background:var(--red);color:var(--bg)}
a{color:inherit;text-decoration:none} a:hover b{text-decoration:underline}
nav{display:flex;gap:1.4rem;align-items:center;overflow-x:auto;white-space:nowrap;padding:1rem 0}
nav strong{font:700 1.5rem Georgia,serif;color:var(--red)}
h2{display:flex;justify-content:space-between;font:700 1.5rem Georgia,serif;margin:2.5rem 0 1rem}
.grid{display:grid;gap:1.2rem;grid-template-columns:repeat(auto-fill,minmax(min(100%,15rem),1fr))}
.pic{display:block;position:relative;aspect-ratio:4/3;border-radius:10px;overflow:hidden;background:linear-gradient(140deg,#0c4a5a,#a53860)}
.pic img{position:absolute;width:100%;height:100%;object-fit:cover}
b{display:block;font:700 1.1rem/1.3 Georgia,serif;margin:.5rem 0 .3rem}
p{margin:0 0 .3rem;color:var(--mute)} small{color:var(--mute)}
.lead{display:grid;gap:1.5rem;align-items:center;grid-template-columns:repeat(auto-fit,minmax(min(100%,22rem),1fr))}
.lead b{font-size:2rem}
.feature{display:grid;gap:1.2rem;grid-template-columns:repeat(auto-fit,minmax(min(100%,18rem),1fr))}
.over{display:flex;flex-direction:column;justify-content:flex-end;position:relative;min-height:22rem;padding:1.2rem;border-radius:10px;overflow:hidden;color:#fff;background:linear-gradient(140deg,#3b1f4f,#0c4a5a)}
.over img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.over span{position:absolute;inset:30% 0 0;background:linear-gradient(transparent,#000d)}
.over b,.over small{position:relative;color:#fff}
.over b{font-size:1.5rem}
"""

def picture(url):
    if not url:
        return ""
    return f'<img src="{html.escape(url)}" alt="" loading="lazy" referrerpolicy="no-referrer" onerror="this.remove()">'

def meta(item):
    d = item[0]
    return html.escape(item[3]) + (", " + d.astimezone(IST).strftime("%d %b %H:%M") if d else "")

def card(item):
    d, title, link, src, img, text = item
    e = html.escape
    return f'<a href="{e(link)}"><span class="pic">{picture(img)}</span><b>{e(title)}</b><p>{e(text)}</p><small>{meta(item)}</small></a>'

def over(item):
    return f'<a class="over" href="{html.escape(item[2])}">{picture(item[4])}<span></span><b>{html.escape(item[1])}</b><small>{meta(item)}</small></a>'

TOPICS = {
    "Sports": "sports?|football|cricket|tennis|olympics?|league|cup|match|coach|goals?|wickets?",
    "Geopolitics": "war|ceasefire|truce|sanctions?|military|troops|nato|diplomat\\w*|missiles?|border|summit|treaty",
    "Politics": "elections?|parliament|government|minister|president|votes?|party|court|law|policy",
    "Business": "business|economy|markets?|trade|tariffs?|banks?|shares|inflation|compan(?:y|ies)|oil prices",
    "Technology": "technology|tech|ai|software|apps?|cyber\\w*|chips?|smartphones?|internet|meta|google|apple",
    "Engineering": "engineering|engineers?|infrastructure|bridges?|tunnels?|railways?|reactors?|construction|5g|satellites?",
    "Science": "science|scientists?|research\\w*|nasa|space|physics|discovery|fossils?",
    "Health": "health|hospitals?|disease|virus|vaccines?|cancer|medical|doctors?|outbreak",
    "Earth": "climate|environment|floods?|storms?|earthquakes?|wildfires?|wildlife|pollution|weather|volcano",
    "Travel": "travel\\w*|tourism|tourists?|flights?|airlines?|airports?|holidays?",
    "Lifestyle": "lifestyle|lifeandstyle|food|fashion|recipes?|family|wellbeing",
    "Entertainment": "films?|movies?|music|actors?|singers?|television|festival|art",
}
BG = "https://feeds.bbci.co.uk/news/{}/rss.xml"
# Feeds that already belong to one topic
TOPIC_FEEDS = [("Science", "BBC", BG.format("science_and_environment")),
    ("Technology", "BBC", BG.format("technology")), ("Business", "BBC", BG.format("business")),
    ("Health", "BBC", BG.format("health")), ("Politics", "The Guardian", GUARDIAN.format("politics")),
    ("Sports", "The Guardian", GUARDIAN.format("sport")), ("Lifestyle", "The Guardian", GUARDIAN.format("lifeandstyle")),
    ("Earth", "The Guardian", GUARDIAN.format("environment")), ("Travel", "The Guardian", GUARDIAN.format("travel"))]
HINTS = {}

def topics_of(item):
    if item[2] in HINTS:
        return [HINTS[item[2]]]
    text = f"{item[1]} {item[5]} {item[2].split('?')[0]}".lower().replace("-", " ").replace("/", " ")
    return [t for t, words in TOPICS.items() if re.search(rf"\b(?:{words})\b", text)]

def slug(name):
    return name.lower().replace(" ", "")

def explore(pool):
    out = ""
    for region, items in pool.items():
        r = slug(region)
        cards = "".join(f'<div data-t="{" ".join(slug(t) for t in topics_of(i))}">{card(i)}</div>' for i in items)
        out += f'<section id="v-{r}" hidden><h2>{region}</h2><div class="grid">{cards}</div><p class="none" hidden>No stories in this topic right now.</p></section>'
    return out

SCRIPT = """<script>
function show(){
  var h=location.hash.slice(1).split('-'),r=h[0],t=h[1],v=document.getElementById('v-'+r);
  document.getElementById('home').hidden=!!v;
  document.querySelectorAll('section[id^="v-"]').forEach(function(s){s.hidden=s!==v});
  document.querySelectorAll('.chips a').forEach(function(a){
    var k=a.dataset.s;
    a.href='#'+(v?r:'world')+(k?'-'+k:'');
    a.classList.toggle('on',!!v&&k===(t||''));
  });
  if(!v)return;
  var n=0;
  v.querySelectorAll('[data-t]').forEach(function(c){c.hidden=!!t&&c.dataset.t.split(' ').indexOf(t)<0;if(!c.hidden)n++});
  v.querySelector('.none').hidden=n>0;
  scrollTo(0,0);
}
addEventListener('hashchange',show);show();
var SITE='global-brief.github.io',PATH='/Global-Brief/';
var COUNTRIES={'India':'en hi bn ur ta te mr gu kn ml pa or','Bangladesh':'bn en','Pakistan':'ur en','Nepal':'ne en',
'China':'zh-CN en','Japan':'ja en','France':'fr en','Germany':'de en','Spain':'es en','Russia':'ru en',
'Saudi Arabia':'ar en','South Africa':'en af zu xh','Kenya':'sw en','Brazil':'pt en','United States':'en es'};
var NAMES={en:'English',hi:'हिन्दी',bn:'বাংলা',ur:'اردو',ta:'தமிழ்',te:'తెలుగు',mr:'मराठी',gu:'ગુજરાતી',kn:'ಕನ್ನಡ',ml:'മലയാളം',pa:'ਪੰਜਾਬੀ',or:'ଓଡ଼ିଆ',ne:'नेपाली','zh-CN':'中文',ja:'日本語',fr:'Français',de:'Deutsch',es:'Español',ru:'Русский',ar:'العربية',af:'Afrikaans',zu:'isiZulu',xh:'isiXhosa',sw:'Kiswahili',pt:'Português'};
var country=document.getElementById('country'),lang=document.getElementById('lang');
Object.keys(COUNTRIES).forEach(function(c){country.add(new Option(c,c))});
country.onchange=function(){
  lang.length=1;
  (COUNTRIES[country.value]||'').split(' ').filter(Boolean).forEach(function(l){lang.add(new Option(NAMES[l],l))});
  lang.disabled=lang.length===1;
};
lang.onchange=function(){
  var l=lang.value;
  if(!l)return;
  location.href=l==='en'?'https://'+SITE+PATH+location.hash:
    'https://'+SITE.replace(/-/g,'--').replace(/[.]/g,'-')+'.translate.goog'+PATH+'?_x_tr_sl=en&_x_tr_tl='+l+'&_x_tr_hl='+l+location.hash;
};
function tick(){
  document.getElementById('clock').textContent=new Date().toLocaleString('en-IN',{timeZone:'Asia/Kolkata',dateStyle:'full',timeStyle:'medium'})+' IST';
}
tick();setInterval(tick,1000);
// reload every 15 minutes to pick up newly published news
setTimeout(function(){location.reload()},900000);
</script>"""

def render(sections, pool):
    e = html.escape
    every = [i for items in sections.values() for i in items]
    every.sort(key=lambda x: x[0] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    # photo stories first for the top of the page
    every.sort(key=lambda x: not x[4])
    top = []
    for item in every:
        if len(top) < 9 and sum(t[3] == item[3] for t in top) < 2:
            top.append(item)
    every = top + [i for i in every if i not in top]
    lead, latest, must, spot = every[0], every[1:5], every[5:8], every[8:9]
    used = {i[2] for i in every[:9]}
    nav = "".join(f'<a href="#{slug(n)}">{e(n)}</a>' for n in pool)
    nav = '<a href="#home">Home</a>' + nav
    body = f'<a class="lead" href="{e(lead[2])}"><span class="pic">{picture(lead[4])}</span><span><small>{meta(lead)}</small><b>{e(lead[1])}</b><p>{e(lead[5])}</p></span></a>'
    if latest:
        body += '<h2>Latest News</h2><div class="grid">' + "".join(map(card, latest)) + '</div>'
    if must:
        body += '<h2>Must Read</h2><div class="feature">' + "".join(map(over, must)) + '</div>'
    if spot:
        body += '<h2>Spotlight</h2>' + over(spot[0])
    for i, (name, items) in enumerate(sections.items()):
        rest = [x for x in items if x[2] not in used][:4]
        if rest:
            body += f'<h2 id="s{i}">{e(name)}</h2><div class="grid">' + "".join(map(card, rest)) + '</div>'
    chips = '<a href="#world" data-s="">All</a>' + "".join(f'<a href="#world-{slug(t)}" data-s="{slug(t)}">{t}</a>' for t in TOPICS)
    now = datetime.now(IST).strftime("%d %B %Y, %H:%M IST")
    welcome = f'<header style="background:#0c4a5a url(&quot;{e(world_map())}&quot;) center/contain no-repeat;color:#fff;text-align:center;padding:2.5rem 1rem;border-radius:12px;margin-bottom:2rem"><div style="font:700 1.8rem Georgia,serif">The world in brief</div><div id="clock" style="font-size:1.2rem"></div><small style="color:#fff">News last updated {now}</small></header>'
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{SITE_NAME}</title><style>{CSS}</style></head><body><div class="notranslate" style="display:flex;gap:.6rem;justify-content:flex-end;padding-top:.8rem"><select id="country" aria-label="Country"><option value="">Country</option></select><select id="lang" aria-label="Language" disabled><option value="">Language</option></select></div><nav><strong>{SITE_NAME}</strong>{nav}</nav><div class="chips">{chips}</div>{welcome}<main><div id="home">{body}</div>{explore(pool)}</main>{SCRIPT}</body></html>'''

def main():
    sections, seen, pool = {}, set(), {}
    for name, feeds in FEEDS.items():
        found = [item for s, u in feeds for item in fetch(s, u)]
        pool[name] = list({i[2]: i for i in found}.values())
        pool[name].sort(key=lambda x: x[0] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        pool[name] = pool[name][:80]
        found.sort(key=lambda x: x[0] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
        keep = []
        for item in found:
            key = item[1].lower()
            if key not in seen and len(keep) < 12 and sum(k[3] == item[3] for k in keep) < 4:
                seen.add(key)
                keep.append(item)
        if keep:
            sections[name] = keep
    if not sections:
        raise SystemExit("No headlines collected; keeping the old page.")
    extra = []
    for topic, source, url in TOPIC_FEEDS:
        for item in fetch(source, url)[:8]:
            HINTS[item[2]] = topic
            extra.append(item)
    everything = {i[2]: i for i in [x for v in pool.values() for x in v] + extra}
    pool["World"] = sorted(everything.values(), key=lambda x: x[0] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)[:200]
    os.makedirs("site", exist_ok=True)
    with open("site/index.html", "w", encoding="utf-8") as f:
        f.write(render(sections, pool))

if __name__ == "__main__":
    main()
