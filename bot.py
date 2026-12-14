import os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

def keep_alive():
    port = int(os.environ.get("PORT", 10000))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
        def log_message(self, *a): pass
    HTTPServer(("0.0.0.0", port), H).serve_forever()

threading.Thread(target=keep_alive, daemon=True).start()

import requests
import re
import time
import json
import os
from urllib.parse import quote_plus
from datetime import datetime, timedelta
from playwright.sync_api import sync_playwright

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8555295746
URL = f"https://api.telegram.org/bot{TOKEN}"
offset = 0
print("BOT ACCESO - ESTETICO + CREDITI")

# ID ESCLUSO DALLA CLASSIFICA
ESCLUSI_ID = ["1224214639"]  # @pictoresellofficial

import urllib.request
import json as _json2
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
def _sb_headers():
    return {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json", "Prefer": "return=representation"}
def carica(nome, default):
    if not SUPABASE_URL or not SUPABASE_KEY:
        try:
            if os.path.exists(nome):
                with open(nome, "r", encoding="utf-8") as f:
                    return _json2.load(f)
        except: pass
        return default
    try:
        req = urllib.request.Request(f"{SUPABASE_URL}/rest/v1/bot_data?key=eq.{nome}", headers={"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}"})
        with urllib.request.urlopen(req, timeout=10) as r:
            rows = _json2.loads(r.read().decode())
            if rows:
                return rows[0].get("data", default)
    except: pass
    return default
def salva(nome, data):
    try:
        if os.path.exists(nome):
            pass
    except: pass
    if not SUPABASE_URL or not SUPABASE_KEY:
        try:
            with open(nome, "w", encoding="utf-8") as f:
                _json2.dump(data, f, ensure_ascii=False, indent=2)
        except: pass
        return
    try:
        payload = _json2.dumps({"key": nome, "data": data}).encode()
        req = urllib.request.Request(f"{SUPABASE_URL}/rest/v1/bot_data?on_conflict=key", data=payload, headers={**_sb_headers(), "Prefer": "resolution=merge-duplicates,return=representation"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            r.read()
    except Exception as e:
        print("Errore salva Supabase:", e)
        
premium = carica("premium.json", {})
annunci = carica("annunci.json", [])
richieste = carica("richieste.json", {})
utenti = carica("utenti.json", {})
stati = {}

def is_premium(user_id):
    if str(user_id) not in premium: return False
    try: return datetime.now() < datetime.fromisoformat(premium[str(user_id)]["scadenza"])
    except: return False
def get_scadenza(user_id):
    try: return premium[str(user_id)]["scadenza"][:10]
    except: return "-"
def get_piano(user_id):
    try: return premium[str(user_id)].get("piano", "1 mese")
    except: return "-"
def pulisci(t):
    return str(t).replace("<","").replace(">","")

def aggiungi_attivita(user_id, username):
    uid = str(user_id)
    ora = datetime.now()
    if uid not in utenti:
        utenti[uid] = {"username": username, "crediti": 0, "messaggi": 0, "ultimo_credito": ora.isoformat()}
    utenti[uid]["username"] = username if username != "utente" else utenti[uid].get("username","utente")
    utenti[uid]["messaggi"] = utenti[uid].get("messaggi", 0) + 1
    try:
        ultimo = datetime.fromisoformat(utenti[uid].get("ultimo_credito", ora.isoformat()))
    except:
        ultimo = ora
    if (ora - ultimo).total_seconds() >= 600:
        utenti[uid]["crediti"] = utenti[uid].get("crediti", 0) + 10
        utenti[uid]["ultimo_credito"] = ora.isoformat()
        salva("utenti.json", utenti)
        return 10
    salva("utenti.json", utenti)
    return 0

def get_crediti(user_id):
    return utenti.get(str(user_id), {}).get("crediti", 0)
def get_messaggi(user_id):
    return utenti.get(str(user_id), {}).get("messaggi", 0)
def conta_richiesta(parola):
    k = parola.lower().strip()
    richieste[k] = richieste.get(k, 0) + 1
    salva("richieste.json", richieste)
    return richieste[k]
def invia(chat, testo):
    r = requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": testo, "parse_mode": "HTML"})
    if r.status_code != 200:
        requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": testo})

SINONIMI = {
    "occhiali": ["occhiali", "sunglasses", "glasses", "occhiale"],
    "pupazzo": ["pupazzo", "peluche", "plush", "puppet", "pupazzi"],
    "cintura": ["cintura", "belt", "cinta"],
    "borsa": ["borsa", "bag", "borsetta"],
    "scarpe": ["scarpe", "scarpa", "sneaker", "sneakers", "shoes"],
    "vestito": ["vestito", "dress", "abito", "vestiti"],
    "lego": ["lego"],
    "orologio": ["orologio", "watch"],
    "portafoglio": ["portafoglio", "wallet"],
    "felpa": ["felpa", "hoodie"],
    "giacca": ["giacca", "jacket"],
    "airpods": ["airpods", "auricolari", "cuffie"],
}

def match_preciso(titolo_low, parole_cerca):
    t = titolo_low.replace("-", " ").replace("_", " ").replace("/", " ")
    t = re.sub(r"\s+", " ", t)
    t_spazi = f" {t} "
    def m(w):
        w = w.lower().strip()
        if w == "lv": return " lv " in t_spazi or "louis vuitton" in t or "louis" in t or "vuitton" in t
        if w in ["airmax","air max"]: return "airmax" in t or "air max" in t
        if w == "skate": return "skate" in t
        if w in SINONIMI: return any(s in t for s in SINONIMI[w])
        if w.isdigit(): return f" {w} " in t_spazi or w in t
        return w in t
    return all(m(w) for w in parole_cerca) if parole_cerca else True

def categoria_giusta(titolo, parole_cerca):
    low = titolo.lower()
    parola = " ".join(parole_cerca).lower()
    if "skate" in parola:
        if any(x in low for x in ["cintura","belt","borsa","bag","portafoglio","wallet","orologio","watch","cappello","occhiali","felpa","giacca","pantaloni","maglia"]): return False
    if "cintura" in parola or "belt" in parola:
        if any(x in low for x in ["scarpe","scarpa","sneaker","skate","airmax","nike","jordan","borsa","bag"]): return False
        if not any(x in low for x in ["cintura","belt","cinta"]): return False
    if "occhiali" in parola:
        if any(x in low for x in ["scarpe","cintura","borsa","felpa","giacca"]): return False
    if "lego" in parola:
        if "lego" not in low: return False
    if "pupazzo" in parola or "peluche" in parola:
        if not any(x in low for x in ["pupazzo","peluche","plush","puppet"]): return False
    if "airpods" in parola:
        if "cover" in low or "custodia" in low: return False
    return True

def prezzo_troppo_basso(titolo, prezzo):
    low = titolo.lower()
    if "lv" in low or "louis" in low or "vuitton" in low: return prezzo < 80
    if "dior" in low or "balenciaga" in low or "gucci" in low:
        if "occhiali" in low: return prezzo < 30
        if "cintura" in low or "borsa" in low: return prezzo < 40
        return prezzo < 20
    if "jordan" in low: return prezzo < 30
    if "nike" in low or "adidas" in low: return prezzo < 10
    if "airpods" in low: return prezzo < 20
    if "cintura" in low or "belt" in low: return prezzo < 20
    if "lego" in low: return prezzo < 5
    return prezzo < 3

def cerca_vinted(parola, max_prezzo=None, limite=20):
    parole_cerca = [w.lower() for w in parola.split() if len(w) >= 1]
    risultati = []
    parole_da_cercare = [parola]
    if "lv" in parole_cerca:
        parole_da_cercare.append(parola.replace("lv", "louis vuitton").replace("  ", " "))
    if "louis" in parole_cerca:
        parole_da_cercare.append(parola.replace("louis vuitton", "lv").replace("louis", "lv"))
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36")
        try:
            pg.goto("https://www.vinted.it/", timeout=30000)
            pg.wait_for_timeout(2000)
            try: pg.get_by_role("button", name="Accetta").click(timeout=3000)
            except: pass
            for parola_search in parole_da_cercare:
                if len(risultati) >= limite: break
                print(f"Vinted cerca: '{parola_search}'")
                for pagina in [1, 2]:
                    api_url = f"/api/v2/catalog/items?page={pagina}&per_page=48&search_text={quote_plus(parola_search)}&order=newest_first"
                    if max_prezzo: api_url += f"&price_to={int(max_prezzo)}"
                    data = pg.evaluate(f"""async () => {{
                        try {{
                            const r = await fetch('{api_url}', {{ headers: {{ 'Accept': 'application/json' }} }});
                            const j = await r.json();
                            return JSON.stringify(j);
                        }} catch(e) {{ return JSON.stringify({{error: String(e)}}); }}
                    }}""")
                    try:
                        j = json.loads(data)
                        items = j.get("items", [])
                        print(f"Vinted '{parola_search}' pagina {pagina}: {len(items)} trovati")
                        for it in items:
                            try:
                                titolo = it.get("title", "") or ""
                                prezzo_str = it.get("price", {}).get("amount", "0") if isinstance(it.get("price"), dict) else it.get("price", "0")
                                prezzo = float(str(prezzo_str).replace(",", "."))
                                if max_prezzo and prezzo > max_prezzo: continue
                                if prezzo <= 0: continue
                                if prezzo_troppo_basso(titolo, prezzo): continue
                                foto = ""
                                photo = it.get("photo", {}) or {}
                                if photo.get("url"): foto = photo["url"]
                                elif it.get("photos"):
                                    foto = it["photos"][0].get("url", "") if isinstance(it["photos"][0], dict) else ""
                                link = it.get("url", "")
                                if not link and it.get("id"): link = f"https://www.vinted.it/items/{it.get('id')}"
                                if not link: continue
                                if not match_preciso(titolo.lower(), parole_cerca): continue
                                if not categoria_giusta(titolo, parole_cerca): continue
                                if any(x[2] == link for x in risultati): continue
                                risultati.append((titolo[:120], prezzo, link, foto))
                                if len(risultati) >= limite: break
                            except: continue
                        if len(risultati) >= limite: break
                    except: continue
        except Exception as e:
            print("Errore cerca_vinted:", e)
        br.close()
    print(f"VINTED FINALI: {len(risultati)} per '{parola}'")
    return risultati

def cerca_ebay(parola, max_prezzo=None, limite=12):
    parole_cerca = [w.lower() for w in parola.split() if len(w) >= 1]
    risultati = []
    with sync_playwright() as p:
        br = p.chromium.launch(headless=True)
        pg = br.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36")
        try:
            url_ebay = f"https://www.ebay.it/sch/i.html?_nkw={quote_plus(parola)}&_sop=10"
            if max_prezzo: url_ebay += f"&_udhi={int(max_prezzo)}"
            pg.goto(url_ebay, timeout=30000)
            pg.wait_for_timeout(4000)
            for _ in range(2):
                pg.mouse.wheel(0, 2500); pg.wait_for_timeout(1000)
            items = pg.query_selector_all('li.s-item')
            visti = set()
            for card in items:
                try:
                    link_el = card.query_selector('a.s-item__link')
                    if not link_el: continue
                    href = link_el.get_attribute("href")
                    if not href or href in visti: continue
                    visti.add(href)
                    title_el = card.query_selector('.s-item__title')
                    titolo = title_el.inner_text().strip()[:150] if title_el else ""
                    if not titolo or "Shop on eBay" in titolo: continue
                    price_el = card.query_selector('.s-item__price')
                    if not price_el: continue
                    txt_prezzo = price_el.inner_text()
                    m = re.search(r"(\d{1,3}(?:[.,]\d{3})*|\d+)[.,](\d{2})", txt_prezzo)
                    if m: prezzo = float((m.group(1).replace(".", "").replace(",", "") + "." + m.group(2)))
                    else:
                        m2 = re.search(r"(\d+)", txt_prezzo)
                        if not m2: continue
                        prezzo = float(m2.group(1))
                    if prezzo <= 0 or prezzo > 10000: continue
                    if max_prezzo and prezzo > max_prezzo: continue
                    if prezzo_troppo_basso(titolo, prezzo): continue
                    img = card.query_selector('img.s-item__image-img')
                    foto = img.get_attribute("src") if img else None
                    if foto and "s-l64" in foto: foto = foto.replace("s-l64", "s-l500")
                    if not match_preciso(titolo.lower(), parole_cerca): continue
                    if not categoria_giusta(titolo, parole_cerca): continue
                    if any(x[2] == href for x in risultati): continue
                    risultati.append((titolo, prezzo, href, foto))
                    if len(risultati) >= limite: break
                except: continue
        except Exception as e:
            print("Errore eBay:", e)
        br.close()
    return risultati

def manda_vetrina(chat, ann, numero=""):
    titolo = pulisci(ann["titolo"]).upper()
    descr = pulisci(ann.get("descrizione",""))
    prezzo = ann["prezzo"]
    foto = ann.get("foto")
    link = ann["link"]
    user = ann.get("user","utente")
    data = ann.get("data","")[:10] if ann.get("data") else ""
    low = ann["titolo"].lower()
    emoji = "✨" if "lv" in low or "louis" in low else "✔️" if "nike" in low else "🏀" if "jordan" in low else "🎧" if "airpods" in low else "🧸" if "pupazzo" in low or "peluche" in low else "👓" if "occhiali" in low else "🧱" if "lego" in low else "👟"
    caption = f"👑 <b>NUOVO IN VETRINA</b> 👑\n"
    caption += "━━━━━━━━━━━━━━━━━━━\n"
    caption += f"{emoji} <b>{titolo}</b>\n"
    caption += "━━━━━━━━━━━━━━━━━━━\n"
    if descr:
        caption += f"📝 <b>Descrizione:</b>\n{descr}\n"
        caption += "━━━━━━━━━━━━━━━━━━━\n"
    caption += f"💰 <b>Prezzo: {prezzo:.0f}€</b>\n"
    caption += f"👤 <b>Venditore:</b> @{user}\n"
    caption += f"📦 <b>Piattaforma:</b> Vinted\n"
    if data: caption += f"📅 <b>Pubblicato:</b> {data}\n"
    caption += "━━━━━━━━━━━━━━━━━━━\n"
    caption += f"⭐ <b>Verificato da @RexonResell</b> ✅\n"
    if numero: caption += f"{numero}\n"
    keyboard = {"inline_keyboard": [
        [{"text": "🛒  COMPRA ORA  🛒", "url": link}],
        [{"text": "💬  CONTATTA VENDITORE", "url": f"https://t.me/{user}" if user != "utente" else "https://t.me/RexonResell"}]
    ]}
    if foto:
        r = requests.post(URL + "/sendPhoto", data={"chat_id": chat, "photo": foto, "caption": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})
        if r.status_code != 200:
            requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})
    else:
        requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})

def manda_annuncio(chat, titolo, prezzo, href, foto, extra="", numero="", descrizione="", fonte="Vinted"):
    titolo_p = pulisci(titolo).upper()
    low = titolo.lower()
    if fonte == "eBay": emoji = "🛒"
    elif fonte == "Community": emoji = "👑"
    else: emoji = "✨" if "lv" in low or "louis" in low else "✔️" if "nike" in low else "🏀" if "jordan" in low else "🎧" if "airpods" in low else "🧸" if "pupazzo" in low or "peluche" in low else "👓" if "occhiali" in low else "🧱" if "lego" in low else "👟"
    caption = f"{emoji} <b>{titolo_p}</b>\n"
    caption += "━━━━━━━━━━━━━━━━━━━\n"
    if descrizione:
        caption += f"📝 {pulisci(descrizione)[:150]}\n"
        caption += "━━━━━━━━━━━━━━━━━━━\n"
    if extra: caption += f"{extra}\n"
    caption += f"💰 <b>Prezzo: {prezzo:.0f}€</b>\n"
    caption += "━━━━━━━━━━━━━━━━━━━\n"
    if fonte == "eBay": caption += numero if numero else "🛒 eBay.it • 🇮🇹 Italia"
    elif fonte == "Community": caption += numero if numero else "👑 Community"
    else: caption += numero if numero else "✨ Vinted • 🇮🇹 Italia"
    btn_text = "🛒  APRI SU VINTED  🛒" if fonte == "Vinted" else "🛒  APRI SU EBAY  🛒" if fonte == "eBay" else "🛒  APRI ANNUNCIO  🛒"
    keyboard = {"inline_keyboard": [[{"text": btn_text, "url": href}]]}
    if foto:
        r = requests.post(URL + "/sendPhoto", data={"chat_id": chat, "photo": foto, "caption": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})
        if r.status_code != 200:
            requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})
    else:
        requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": caption, "parse_mode": "HTML", "reply_markup": json.dumps(keyboard)})

try:
    r = requests.get(URL + "/getUpdates", params={"timeout": 5}).json()
    if r.get("result"): offset = r["result"][-1]["update_id"] + 1
except: pass

while True:
    try:
        r = requests.get(URL + "/getUpdates", params={"offset": offset, "timeout": 30}).json()
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            msg = u.get("message", {})
            chat = msg.get("chat", {}).get("id")
            user_id = msg.get("from", {}).get("id")
            username = msg.get("from", {}).get("username", "utente")
            testo = msg.get("text", "")
            foto_id = msg["photo"][-1]["file_id"] if msg.get("photo") else None
            if not chat: continue
            print(f"Ricevuto: {testo} | da @{username} | ID: {user_id}")
            if testo:
                aggiungi_attivita(user_id, username)
            if chat in stati and testo and not testo.startswith("/"):
                st = stati[chat]
                if st["step"] == "titolo":
                    st["dati"]["titolo"] = testo; st["step"] = "descrizione"
                    invia(chat, "📝 <b>PASSO 2/5 - DESCRIZIONE</b>\n\nScrivi una bella descrizione"); continue
                if st["step"] == "descrizione":
                    st["dati"]["descrizione"] = testo; st["step"] = "prezzo"
                    invia(chat, "💰 <b>PASSO 3/5 - PREZZO</b>\n\nScrivi il prezzo (solo numero)"); continue
                if st["step"] == "prezzo":
                    try: st["dati"]["prezzo"] = float(re.sub(r"[^0-9.]", "", testo))
                    except: st["dati"]["prezzo"] = 0
                    st["step"] = "foto"
                    invia(chat, "📸 <b>PASSO 4/5 - FOTO</b>\n\n⚠️ <b>FOTO OBBLIGATORIA</b>"); continue
            if chat in stati and foto_id and stati[chat]["step"] == "foto":
                stati[chat]["dati"]["foto"] = foto_id; stati[chat]["step"] = "link"
                invia(chat, "🔗 <b>PASSO 5/5 - LINK</b>\n\nManda il link Vinted"); continue
            if chat in stati and testo and stati[chat]["step"] == "link":
                dati = stati[chat]["dati"]
                if not dati.get("foto"):
                    invia(chat, "❌ <b>Senza foto non posso pubblicare!</b>"); del stati[chat]; continue
                nuovo = {"titolo": dati["titolo"], "descrizione": dati.get("descrizione",""), "prezzo": dati["prezzo"], "foto": dati.get("foto"), "link": testo, "user": username, "data": datetime.now().isoformat()}
                annunci.append(nuovo); salva("annunci.json", annunci); del stati[chat]
                invia(chat, "🎉 <b>ANNUNCIO PUBBLICATO!</b> 🎉\n\nEcco come lo vedono tutti 👇")
                manda_vetrina(chat, nuovo, numero="✨ Anteprima")
                continue
            if not testo: continue
            if testo.startswith("/mioid"):
                invia(chat, f"🆔 <b>IL TUO ID È:</b>\n{user_id}\n\n📩 Copia questo numero e mandalo a @RexonResell")
            elif testo.startswith("/crediti"):
                invia(chat, f"🪙 <b>I TUOI CREDITI</b>\n━━━━━━━━━━━━━━━━━━━\n👤 @{username}\n🪙 <b>Crediti: {get_crediti(user_id)}</b>\n💬 <b>Messaggi: {get_messaggi(user_id)}</b>\n\n⏰ <b>+10 crediti ogni 10 minuti</b> se sei attivo nel bot\n🏆 Vedi i più attivi con /classifica")
            elif testo.startswith("/classifica"):
                if not utenti:
                    invia(chat, "📊 Ancora nessuno attivo")
                else:
                    filtrati = {}
                    for uid, info in utenti.items():
                        if str(uid) in ESCLUSI_ID:
                            continue
                        uname = str(info.get("username", "")).lower()
                        if "picto" in uname:
                            continue
                        filtrati[uid] = info
                    ordinati = sorted(filtrati.items(), key=lambda x: x[1].get("messaggi", 0), reverse=True)[:10]
                    if not ordinati:
                        invia(chat, "📊 Ancora nessuno attivo")
                    else:
                        txt = "🏆 <b>CLASSIFICA MEMBRI PIÙ ATTIVI</b>\n━━━━━━━━━━━━━━━━━━━\n"
                        for i, (uid, info) in enumerate(ordinati, 1):
                            medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else "▫️"
                            uname = info.get("username", "utente")
                            txt += f"{medal} {i}. @{uname} — <b>{info.get('messaggi',0)} messaggi</b> • 🪙 {info.get('crediti',0)} crediti\n"
                        txt += "\n⏰ <b>+10 crediti ogni 10 minuti</b> se sei attivo\n🪙 Vedi i tuoi con /crediti"
                        invia(chat, txt)
            elif testo.startswith("/start") or testo.startswith("/help") or testo.startswith("/comandi"):
                if is_premium(user_id):
                    stato = f"✅ <b>ATTIVO</b> 👑\n📦 Piano: {get_piano(user_id)}\n📅 Scade: {get_scadenza(user_id)}"
                else:
                    stato = f"❌ <b>SCADUTO</b> il {get_scadenza(user_id)}" if str(user_id) in premium else "❌ <b>NON ATTIVO</b>"
                welcome = (
                    "👋 <b>CIAO, BENVENUTO!</b> 👋\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "🛍️ <b>IL TUO BOT VINTED + EBAY</b>\n"
                    "Qualsiasi cosa cerchi, solo quella cosa\n"
                    "━━━━━━━━━━━━━━━━━━━\n\n"
                    f"📱 <b>IL TUO STATO</b>\n💎 Premium: {stato}\n🆔 ID: {user_id}\n🪙 Crediti: <b>{get_crediti(user_id)}</b>\n\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "📋 <b>COMANDI</b>\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "🔍 /cerca — Cerca qualsiasi cosa\n"
                    "🛍️ /vetrina — Vetrina Community\n"
                    "💎 /abbonati — Diventa Premium\n"
                    "📝 /posta — Pubblica in vetrina\n"
                    "🆔 /mioid — Il tuo ID\n"
                    "🔥 /richieste — I più richiesti\n"
                    "🏆 /classifica — Membri più attivi\n"
                    "🪙 /crediti — I tuoi crediti\n"
                    "📋 /start — Comandi\n\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "🛍️ <b>VETRINA</b>\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "Foto grande, descrizione, prezzo, venditore\n"
                    "Tutti possono vedere, solo Premium può pubblicare\n\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "⏰ <b>CREDITI</b>\n"
                    "━━━━━━━━━━━━━━━━━━━\n"
                    "+10 crediti ogni 10 minuti se sei attivo\n"
                    "🏆 I più attivi in /classifica\n\n"
                    "📩 Assistenza: @RexonResell"
                )
                requests.post(URL + "/sendMessage", data={"chat_id": chat, "text": welcome, "parse_mode": "HTML"})
            elif testo.startswith("/abbonati"):
                if is_premium(user_id):
                    invia(chat, f"✅ <b>SEI GIÀ PREMIUM</b> 👑\n\n📦 Piano: {get_piano(user_id)}\n📅 Scade: {get_scadenza(user_id)}")
                else:
                    invia(chat,
                        "💎 <b>DIVENTA PREMIUM</b> 💎\n"
                        "━━━━━━━━━━━━━━━━━━━\n"
                        "✨ Vetrina super bella con foto grande\n"
                        "🔥 Appaiono quando la gente cerca + in /vetrina\n"
                        "━━━━━━━━━━━━━━━━━━━\n\n"
                        "💰 <b>LE OFFERTE:</b>\n\n"
                        "🥉 <b>1 MESE</b> - 4,99€\n\n"
                        "🥈 <b>3 MESI</b> - 12,99€\n\n"
                        "🥇 <b>6 MESI</b> - 24,99€\n\n"
                        "👑 <b>12 MESI</b> - 39,99€\n\n"
                        "━━━━━━━━━━━━━━━━━━━\n"
                        "📩 <b>PER PAGARE SCRIVI SOLO A:</b>\n@RexonResell\n\n"
                        f"Il tuo ID: {user_id}\n"
                        "Ti attivo subito! ⚡"
                    )
            elif testo.startswith("/attiva"):
                if user_id != ADMIN_ID:
                    invia(chat, "⛔ <b>SOLO IL PROPRIETARIO PUÒ ATTIVARE</b>\n\n📩 Scrivi a @RexonResell")
                else:
                    parts = testo.split()
                    if len(parts) >= 2:
                        try: tid = int(parts[1].replace("@",""))
                        except: tid = None
                        piano_txt = parts[2].lower() if len(parts) >= 3 else "1mese"
                        if piano_txt in ["1mese","1","30","1m"]: giorni, piano_nome = 30, "1 Mese"
                        elif piano_txt in ["3mesi","3","90","3m"]: giorni, piano_nome = 90, "3 Mesi"
                        elif piano_txt in ["6mesi","6","180","6m"]: giorni, piano_nome = 180, "6 Mesi"
                        elif piano_txt in ["12mesi","1anno","12","365","1a","anno","12m"]: giorni, piano_nome = 365, "12 Mesi"
                        else: giorni, piano_nome = 30, "1 Mese"
                        if tid:
                            scad = (datetime.now() + timedelta(days=giorni)).isoformat()
                            premium[str(tid)] = {"scadenza": scad, "piano": piano_nome}
                            salva("premium.json", premium)
                            invia(chat, f"✅ <b>ATTIVATO!</b> ✅\n\n👤 ID: {tid}\n📦 Piano: {piano_nome}\n📅 Scade: {scad[:10]}")
                            invia(tid, f"🎉 <b>SEI PREMIUM!</b> 🎉\n\n👑 Piano: {piano_nome}\n📅 Scade: {scad[:10]}\n\n✅ Ora usa /posta!")
                        else:
                            invia(chat, "❌ Scrivi così:\n/attiva 123456789 1mese")
                    else:
                        invia(chat, "✍️ /attiva ID PIANO\nEs. /attiva 123456789 6mesi")
            elif testo.startswith("/premium") and user_id == ADMIN_ID:
                if not premium:
                    invia(chat, "Nessun premium")
                else:
                    txt = "👑 <b>LISTA PREMIUM</b> 👑\n━━━━━━━━━━━━━━━━━━━\n"
                    for uid, info in premium.items():
                        try: scad = datetime.fromisoformat(info["scadenza"])
                        except: scad = datetime.now()
                        stato = "✅ Attivo" if datetime.now() < scad else "❌ SCADUTO"
                        txt += f"ID {uid} - {info.get('piano','?')} - {stato} fino al {info['scadenza'][:10]}\n"
                    invia(chat, txt)
            elif testo.startswith("/premium"):
                invia(chat, "⛔ Solo il proprietario")
            elif testo.startswith("/posta"):
                if not is_premium(user_id):
                    invia(chat, "🔒 <b>SOLO PREMIUM</b> 🔒\n\n📩 Scrivi a @RexonResell\n/abbonati - Da 4,99€")
                else:
                    stati[chat] = {"step": "titolo", "dati": {}}
                    invia(chat, "📝 <b>NUOVO ANNUNCIO IN VETRINA</b> 📝\n\n<b>PASSO 1/5 - TITOLO</b>\n\nScrivi il titolo BELLO e PRECISO")
            elif testo.startswith("/vetrina"):
                if not annunci:
                    invia(chat, "🛍️ <b>VETRINA VUOTA</b> 🛍️\n\nAncora nessun articolo.\n\n💎 Sei Premium? Pubblica con /posta\n📩 Non sei Premium? Scrivi a @RexonResell")
                else:
                    invia(chat, f"🛍️ <b>VETRINA COMMUNITY</b> 🛍️\n━━━━━━━━━━━━━━━━━━━\n✨ <b>{len(annunci)} articoli super belli</b>\n👀 Tutti possono vedere\n💎 Solo Premium può pubblicare\n━━━━━━━━━━━━━━━━━━━")
                    for i, ann in enumerate(reversed(annunci[-15:]), 1):
                        manda_vetrina(chat, ann, numero=f"✨ {i}/{len(annunci)} • Vetrina")
                        time.sleep(0.6)
                    invia(chat, "✅ <b>Fine vetrina</b> ✅\n💎 Vuoi pubblicare anche tu? /abbonati - Da 4,99€\n📩 Scrivi a @RexonResell")
            elif testo.startswith("/richieste"):
                if not richieste:
                    invia(chat, "📊 Ancora nessuna richiesta")
                else:
                    ordinate = sorted(richieste.items(), key=lambda x: x[1], reverse=True)[:10]
                    txt = "🔥 <b>I PIÙ RICHIESTI</b> 🔥\n━━━━━━━━━━━━━━━━━━━\n"
                    for i, (k, v) in enumerate(ordinate, 1):
                        fuoco = "🔥" if v >= 5 else "⭐" if v >= 3 else "👀"
                        txt += f"{i}. {fuoco} <b>{k}</b> - {v} volte\n"
                    txt += "\n💡 Hai uno di questi? Postalo con /posta!"
                    invia(chat, txt)
            elif testo.startswith("/cerca"):
                resto = testo.replace("/cerca", "", 1).strip()
                m_prezzo = re.search(r"(\d+)\s*(?:€|euro|eur)", resto, re.IGNORECASE)
                max_prezzo = float(m_prezzo.group(1)) if m_prezzo else None
                parola = re.sub(r"\d+\s*(?:€|euro|eur)", "", resto, flags=re.IGNORECASE).strip()
                if not parola: continue
                quante = conta_richiesta(parola)
                if quante >= 5:
                    invia(chat, f"🔥🔥 <b>RICHIESTISSIMO!</b> 🔥🔥\n{parola} cercato {quante} volte!")
                att = f"✨ <b>RICERCA IN CORSO</b> ✨\n━━━━━━━━━━━━━━━━━━━\n🔍 {parola}\n"
                if max_prezzo: att += f"💰 <b>Prezzo massimo: {int(max_prezzo)}€</b>\n"
                att += "🎯 Solo quella cosa, precisa\n🎯 Cerco su Vinted + eBay + Community..."
                invia(chat, att)
                trovati = []
                parole_c_list = [w.lower() for w in parola.split() if len(w) >= 1]
                for ann in annunci:
                    tit = ann["titolo"].lower()
                    if match_preciso(tit, parole_c_list) and categoria_giusta(ann["titolo"], parole_c_list):
                        if max_prezzo and ann["prezzo"] > max_prezzo: continue
                        if prezzo_troppo_basso(ann["titolo"], ann["prezzo"]): continue
                        trovati.append(ann)
                if trovati:
                    invia(chat, f"📌 <b>ANNUNCI COMMUNITY</b> ({len(trovati)}) 👑")
                    for ann in trovati[:5]:
                        manda_vetrina(chat, ann, numero="📌 Community")
                        time.sleep(0.6)
                ris_vinted = cerca_vinted(parola, max_prezzo, limite=20)
                if ris_vinted:
                    invia(chat, f"🛍️ <b>DA VINTED</b> ({len(ris_vinted)}) • 🇮🇹 Italia")
                    for idx, (txt, prezzo, href, foto) in enumerate(ris_vinted, 1):
                        manda_annuncio(chat, txt, prezzo, href, foto, numero=f"✨ {idx}/{len(ris_vinted)} • Vinted", fonte="Vinted")
                        time.sleep(0.4)
                ris_ebay = cerca_ebay(parola, max_prezzo, limite=12)
                if ris_ebay:
                    invia(chat, f"🛒 <b>DA EBAY</b> ({len(ris_ebay)}) • 🇮🇹 Italia")
                    for idx, (txt, prezzo, href, foto) in enumerate(ris_ebay, 1):
                        manda_annuncio(chat, txt, prezzo, href, foto, numero=f"🛒 {idx}/{len(ris_ebay)} • eBay", fonte="eBay")
                        time.sleep(0.4)
                if not ris_vinted and not ris_ebay and not trovati:
                    if max_prezzo:
                        invia(chat, f"😔 <b>Niente {parola} sotto {int(max_prezzo)}€</b>\n\n💡 Prova ad alzare il prezzo:\n/cerca {parola} 500€")
                    else:
                        invia(chat, f"😔 <b>Niente di preciso per {parola}</b>")
                else:
                    invia(chat, "✅ <b>Fine risultati</b> ✅\n🔍 Vedi anche /vetrina")
    except Exception as e:
        print("Errore:", e); time.sleep(3)
