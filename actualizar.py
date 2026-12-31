"""Lo ejecuta GitHub Actions: crea noticias.json y una copia de respaldo de ESPN."""
import json, os, re, shutil, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

def foto(item, enlace):
    for hijo in item:  # imagen incluida en el feed
        if hijo.tag.endswith(("enclosure", "}content", "}thumbnail")) and hijo.get("url"):
            return hijo.get("url")
    texto = " ".join(h.text or "" for h in item)
    m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)', texto)
    if not m and "news.google" not in enlace:  # si no, la foto principal del artículo
        try:
            m = re.search(r'property=["\']og:image["\'][^>]*content=["\'](https?://[^"\']+)', bajar(enlace).decode("utf-8", "ignore"))
        except Exception:
            pass
    return m.group(1) if m else ""

def bajar(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read()

noticias = []
for f in json.load(open("sportlivevzla.json", encoding="utf-8"))["feeds"]:
    google = "https://news.google.com/rss/search?hl=es-419&gl=VE&ceid=VE:es-419&q=" + urllib.parse.quote(f"site:{f['dominio']} when:7d")
    for url in (f["url"], google):  # si falla el feed del portal, usa Google Noticias
        try:
            items = ET.fromstring(bajar(url)).findall("./channel/item")[:6]
            nuevas = [{"imagen": foto(i, i.findtext("link")), "titulo": i.findtext("title"), "enlace": i.findtext("link"), "fuente": f["nombre"],
                       "fecha": parsedate_to_datetime(i.findtext("pubDate")).isoformat()} for i in items]
        except Exception as e:
            print("Falló", url, e)
            continue
        if nuevas:
            print(f["nombre"], len(nuevas), "noticias desde", url)
            noticias += nuevas
            break

noticias.sort(key=lambda n: datetime.fromisoformat(n["fecha"]).timestamp(), reverse=True)
json.dump(noticias, open("noticias.json", "w", encoding="utf-8"), ensure_ascii=False)

dia = (datetime.now(timezone.utc) - timedelta(hours=10)).strftime("%Y%m%d")
shutil.rmtree("datos", ignore_errors=True)
os.makedirs("datos")
for liga in ("basketball/nba", "soccer/esp.1", "soccer/eng.1", "soccer/uefa.champions"):
    try:
        datos = bajar(f"https://site.api.espn.com/apis/site/v2/sports/{liga}/scoreboard?dates={dia}")
        open(f"datos/{liga.replace('/', '-')}-{dia}.json", "wb").write(datos)
    except Exception as e:
        print("Falló ESPN", liga, e)

# Historial: guarda los juegos terminados de hoy y de ayer
API = "https://statsapi.mlb.com/api/v1/schedule?"
ESPN = "https://site.api.espn.com/apis/site/v2/sports/"

def beisbol(fecha, filtro):
    d = json.loads(bajar(f"{API}{filtro}&date={fecha}"))
    return [{"equipo1": g["teams"]["away"]["team"]["name"], "puntos1": g["teams"]["away"].get("score"),
             "equipo2": g["teams"]["home"]["team"]["name"], "puntos2": g["teams"]["home"].get("score")}
            for x in d.get("dates", []) for g in x["games"] if g["status"]["abstractGameState"] == "Final"]

def espn(fecha, liga):
    d = json.loads(bajar(f"{ESPN}{liga}/scoreboard?dates={fecha.replace('-', '')}"))
    juegos = []
    for ev in d.get("events", []):
        if ev["status"]["type"]["state"] == "post":
            a, b = ev["competitions"][0]["competitors"][:2]
            juegos.append({"equipo1": a["team"]["displayName"], "puntos1": a.get("score"),
                           "equipo2": b["team"]["displayName"], "puntos2": b.get("score")})
    return juegos

LIGAS = {"LVBP": (beisbol, "sportId=17&leagueId=135"), "MLB": (beisbol, "sportId=1"),
         "NBA": (espn, "basketball/nba"), "LaLiga": (espn, "soccer/esp.1"),
         "Premier League": (espn, "soccer/eng.1"), "Champions League": (espn, "soccer/uefa.champions")}
os.makedirs("historial", exist_ok=True)
base = datetime.now(timezone.utc) - timedelta(hours=10)
for atras in (1, 0):
    fecha = (base - timedelta(days=atras)).strftime("%Y-%m-%d")
    ruta = f"historial/{fecha}.json"
    guardado = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    for nombre, (funcion, filtro) in LIGAS.items():
        try:
            juegos = funcion(fecha, filtro)
            if juegos:
                guardado[nombre] = juegos
        except Exception as e:
            print("Historial, falló", nombre, fecha, e)
    if guardado:
        json.dump(guardado, open(ruta, "w", encoding="utf-8"), ensure_ascii=False)
dias = sorted((f[:-5] for f in os.listdir("historial") if f != "index.json"), reverse=True)
json.dump(dias, open("historial/index.json", "w"))
