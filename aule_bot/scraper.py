###################################
#scraper.py (L'operaio): Si occupa solo di collegarsi al sito SWAS e scaricare i dati grezzi.
###################################

import asyncio
from datetime import date, datetime
import logging
import re
import time
from zoneinfo import ZoneInfo
import httpx
from bs4 import BeautifulSoup

SWAS_URL = "https://www.swas.polito.it/dotnet/orari_lezione_pub/mobile/ricerca_aule_libere.aspx"
HEADERS = {"User-Agent": "Mozilla/5.0"}

ITALY_TZ = ZoneInfo("Europe/Rome")
CACHE_TTL_ATTIVO = 300       # 5 minuti: lun-sab, 08:00-20:00
CACHE_TTL_INATTIVO = 7200    # 2 ore: notte (20:00-08:00) e domenica
CACHE_TTL_SECONDS = CACHE_TTL_ATTIVO
FORCE_REFRESH_COOLDOWN = 60  # Cooldown globale per il tasto 🔄 Aggiorna

_cache_dati: dict | None = None
_cache_timestamp: float = 0.0
_cache_date: date | None = None
_fetch_lock: asyncio.Lock | None = None

logger = logging.getLogger(__name__)


def _ora_italia() -> datetime:
    return datetime.now(ITALY_TZ)


def _is_orario_attivo(now: datetime | None = None) -> bool:
    """True dal lunedì al sabato tra le 08:00 e le 19:59 (ora italiana)."""
    now = now or _ora_italia()
    return now.weekday() < 6 and 8 <= now.hour < 20


def _get_ttl_corrente(now: datetime | None = None) -> int:
    return CACHE_TTL_ATTIVO if _is_orario_attivo(now) else CACHE_TTL_INATTIVO


def _parse_fine_prima_fascia(dati: dict, now: datetime) -> datetime | None:
    """Estrae l'ora di fine della prima fascia in cache (es. '10:00-11:30' -> 11:30)."""
    if not dati:
        return None
    prima_fascia = next(iter(dati))
    match = re.search(r"-\s*(\d{1,2}):(\d{2})", prima_fascia)
    if not match:
        return None
    ore, minuti = int(match.group(1)), int(match.group(2))
    if not (0 <= ore <= 23 and 0 <= minuti <= 59):
        return None
    return now.replace(hour=ore, minute=minuti, second=0, microsecond=0)


def _get_lock() -> asyncio.Lock:
    """Restituisce il lock asincrono condiviso, creandolo lazily nell'event loop attivo."""
    global _fetch_lock
    if _fetch_lock is None:
        _fetch_lock = asyncio.Lock()
    return _fetch_lock


def _parsa_html_swas(html: str) -> dict:
    """Estrae dal markup HTML SWAS la mappa {fascia_oraria: [aule]}."""
    dati_orari = {}
    soup = BeautifulSoup(html, 'html.parser')
    aule_spans = soup.find_all('span', id=re.compile("lbl_AuleLibere"))

    for span_aula in aule_spans:
        testo_aule = span_aula.text.strip()
        if not testo_aule:
            continue

        # Trova orario risalendo alla riga
        riga_padre = span_aula.find_parent('tr')
        if riga_padre:
            span_orario = riga_padre.find('span', id=re.compile("lbl_FasciaOraria"))
            if span_orario:
                orario = span_orario.text.strip()
            else:
                celle = riga_padre.find_all('td')
                orario = celle[0].text.strip() if celle else ""

            if orario:
                # Pulizia lista
                lista_sporca = testo_aule.split(',')
                lista_pulita = [a.strip() for a in lista_sporca if a.strip()]

                dati_orari[orario] = lista_pulita

    return dati_orari


def has_valid_cache(now: datetime | None = None) -> bool:
    """Indica se la cache in memoria è popolata, valida per TTL e nella stessa fascia oraria."""
    now = now or _ora_italia()
    if _cache_dati is None or _cache_date != now.date():
        return False
    if (time.monotonic() - _cache_timestamp) >= _get_ttl_corrente(now):
        return False
    fine_fascia = _parse_fine_prima_fascia(_cache_dati, now)
    if fine_fascia is not None and now >= fine_fascia:
        return False
    return True


async def get_dati_swas(force_refresh: bool = False) -> dict | None:
    """
    Restituisce un dizionario:
    { "14:30-16:00": ["Aula 1", "Aula 3"], ... }
    Usa la cache in memoria se valida; altrimenti scarica in modo asincrono da SWAS.
    """
    global _cache_dati, _cache_timestamp, _cache_date

    if not force_refresh and has_valid_cache():
        return _cache_dati

    async with _get_lock():
        if not force_refresh and has_valid_cache():
            return _cache_dati

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(SWAS_URL, headers=HEADERS)

            if response.status_code != 200:
                logger.warning("SWAS ha risposto con status %s", response.status_code)
                return _cache_dati

            dati = await asyncio.to_thread(_parsa_html_swas, response.text)
            _cache_dati = dati
            _cache_timestamp = time.monotonic()
            _cache_date = _ora_italia().date()
            return _cache_dati

        except Exception as e:
            logger.error("❌ Errore scraping: %s", e)
            return _cache_dati


async def forza_aggiornamento_con_cooldown() -> tuple[dict | None, int]:
    """
    Forza il refresh da SWAS rispettando il cooldown globale.
    Restituisce (dati, secondi_attesa_rimanenti). Se secondi_attesa_rimanenti > 0,
    restituisce i dati in cache senza effettuare richieste HTTP.
    """
    elapsed = time.monotonic() - _cache_timestamp
    if has_valid_cache() and elapsed < FORCE_REFRESH_COOLDOWN:
        rimanenti = max(1, int(FORCE_REFRESH_COOLDOWN - elapsed))
        return _cache_dati, rimanenti

    dati = await get_dati_swas(force_refresh=True)
    return dati, 0


def _calcola_prossimo_sleep(now: datetime | None = None) -> float:
    """Calcola i secondi fino al prossimo polling allineandosi a cambi fascia e apertura mattutina."""
    now = now or _ora_italia()
    base = float(_get_ttl_corrente(now))

    if _is_orario_attivo(now):
        fine_fascia = _parse_fine_prima_fascia(_cache_dati, now) if _cache_dati else None
        if fine_fascia is not None and fine_fascia > now:
            sec_a_cambio = (fine_fascia - now).total_seconds() + 2.0
            return max(5.0, min(base, sec_a_cambio))
        return base

    if now.weekday() < 6 and now.hour < 8:
        apertura = now.replace(hour=8, minute=0, second=5, microsecond=0)
        sec_alle_8 = (apertura - now).total_seconds()
        return max(5.0, min(base, sec_alle_8))

    return base


async def loop_aggiornamento_cache(intervallo: int | None = None):
    """Aggiorna periodicamente la cache SWAS in background con schedule adattivo."""
    while True:
        try:
            await get_dati_swas(force_refresh=True)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error("❌ Errore aggiornamento cache background: %s", e)

        attesa = float(intervallo) if intervallo is not None else _calcola_prossimo_sleep()
        await asyncio.sleep(attesa)
