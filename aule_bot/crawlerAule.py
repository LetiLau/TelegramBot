import json
import os
import re
from urllib.parse import urljoin

import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(BASE_DIR, "aule_prese.json")
POLIBERO_URL = "https://polibero.alpify.me/"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def _extract_js_single_quoted_string(js_text: str, start_idx: int) -> str:
    """Estrae e decodifica una stringa JS delimitata da apici singoli."""
    buf = []
    i = start_idx
    n = len(js_text)
    while i < n:
        ch = js_text[i]
        if ch == "\\" and i + 1 < n:
            nxt = js_text[i + 1]
            if nxt == "'":
                buf.append("'")
                i += 2
            elif nxt == "\\":
                buf.append("\\")
                i += 2
            elif nxt == "x" and i + 3 < n:
                buf.append(chr(int(js_text[i + 2 : i + 4], 16)))
                i += 4
            elif nxt == "u" and i + 5 < n:
                buf.append(chr(int(js_text[i + 2 : i + 6], 16)))
                i += 6
            else:
                buf.append(ch)
                buf.append(nxt)
                i += 2
        elif ch == "'":
            break
        else:
            buf.append(ch)
            i += 1
    return "".join(buf)


def _fetch_rooms_info() -> list[dict]:
    """Scarica l'anagrafica aule dal bundle Next.js di PoLibero."""
    resp = requests.get(POLIBERO_URL, headers=HEADERS, timeout=15)
    resp.raise_for_status()

    chunk_paths = list(dict.fromkeys(re.findall(r'/_next/static/chunks/[^"\']+\.js', resp.text)))
    for path in chunk_paths:
        chunk_url = urljoin(POLIBERO_URL, path)
        chunk_resp = requests.get(chunk_url, headers=HEADERS, timeout=15)
        chunk_resp.raise_for_status()
        js_text = chunk_resp.text

        idx = js_text.find('"has_power_sockets"')
        if idx == -1:
            continue

        start = js_text.rfind("JSON.parse('", 0, idx)
        if start == -1:
            raise ValueError(f"Struttura JSON.parse('...') non trovata in {chunk_url}")

        raw_json = _extract_js_single_quoted_string(js_text, start + len("JSON.parse('"))
        return json.loads(raw_json)

    raise RuntimeError("Dataset 'has_power_sockets' non trovato nei chunk JS di PoLibero.")


def trova_aule_con_prese():
    print("🌐 Scarico anagrafica aule da PoLibero...")
    try:
        rooms = _fetch_rooms_info()
    except Exception as e:
        print(f"❌ Errore durante il recupero dati: {e}")
        return

    nomi_aule_finali = sorted(
        {
            r["room_name"].strip()
            for r in rooms
            if r.get("has_power_sockets") is True
            and r.get("site_name") == "Sede Centrale"
            and r.get("room_name")
        }
    )

    if not nomi_aule_finali:
        print("❌ Nessuna aula con prese trovata per Sede Centrale.")
        return

    vecchie = set()
    if os.path.exists(OUTPUT_PATH):
        try:
            with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
                vecchie = {a.strip() for a in json.load(f)}
        except Exception:
            vecchie = set()

    nuove = set(nomi_aule_finali)
    aggiunte = sorted(nuove - vecchie)
    rimosse = sorted(vecchie - nuove)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(nomi_aule_finali, f, indent=4, ensure_ascii=False)

    print(f"✅ Trovate {len(nomi_aule_finali)} aule con prese in Sede Centrale.")
    if aggiunte:
        print(f"➕ Aggiunte ({len(aggiunte)}): {aggiunte}")
    if rimosse:
        print(f"➖ Rimosse ({len(rimosse)}): {rimosse}")
    if not aggiunte and not rimosse:
        print("ℹ️ Nessuna variazione rispetto al file precedente.")
    print(f"💾 Salvato in '{OUTPUT_PATH}'!")


if __name__ == "__main__":
    trova_aule_con_prese()
