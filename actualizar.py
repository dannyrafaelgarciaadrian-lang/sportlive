"""Lo ejecuta GitHub Actions: crea noticias.json y una copia de respaldo de ESPN."""
import json, os, shutil, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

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
            nuevas = [{"titulo": i.findtext("title"), "enlace": i.findtext("link"), "fuente": f["nombre"],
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
