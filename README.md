# PoliToRoomsBot — Hub Multi-Bot Telegram

Repository dell'hub Telegram (`main_hub.py`) dedicato agli studenti del **Politecnico di Torino**.  
Il progetto avvia più bot Telegram in parallelo all'interno di un unico processo asincrono.

---

## Funzionalità dei Bot

### 1. AuleBot (`aule_bot/`)
Bot per consultare in tempo reale le aule libere della **Sede Centrale** (Corso Duca degli Abruzzi) tramite scraping del portale mobile SWAS del PoliTo:
- **Fonte dati:** `https://www.swas.polito.it/dotnet/orari_lezione_pub/mobile/ricerca_aule_libere.aspx`
- **Filtro prese elettriche:** evidenzia le aule dotate di prese (`🔌`) basandosi sul database locale `aule_bot/aule_prese.json`.
- **Modalità Maratona:** individua le aule libere per due fasce orarie consecutive (3+ ore).
- **Link Google Maps:** ogni nome aula è cliccabile e rimanda all'ingresso del relativo padiglione (`aule_bot/mappe.py`).
- **Suggerimenti:** consente agli utenti di inviare segnalazioni o richieste direttamente all'amministratore.

**Comandi disponibili:**
- `/start` — Avvia il bot mostrando saluto, info e guida ai comandi.
- `/info` — Mostra le informazioni sul funzionamento del bot e sulla sede.
- `/help` — Mostra l'elenco dei comandi con i bottoni di azione rapida.
- `/aule`, `/auleAll`, `/auleall` — Elenca tutte le aule libere per ciascuna fascia oraria.
- `/prese` — Filtra e mostra solo le aule libere dotate di prese elettriche.
- `/maratona` — Mostra le aule libere per almeno due turni consecutivi.
- `/suggest <messaggio>` — Invia un suggerimento all'amministratore (`ADMIN_ID`).

### 2. AppuntiBot (`appunti_bot/`)
Bot con catalogo interattivo tramite bottoni inline per la consultazione e richiesta di appunti universitari:
- **Catalogo per anno e materia:** definito in `appunti_bot/content.py` e gestito dai moduli dedicati in `appunti_bot/materie/` (Fisica 1, Chimica, Algebra Lineare e Geometria, Elettromagnetismo e Teoria dei Circuiti).
- **Anteprime PDF demo:** invio di estratti demo dalla cartella `appunti_bot/files/`.
- **Gestione richieste/ordini:** notifica automatica su Telegram all'amministratore (`ADMIN_ID`) tramite `appunti_bot/utils.py`.

### 3. Componenti Opzionali / Legacy
- **`oracle_logic/oracle_cloud_worker.py`**: worker opzionale (attualmente commentato in `main_hub.py`) per il provisioning automatico di una VM ARM (`VM.Standard.A1.Flex`) su Oracle Cloud con notifiche di stato via Telegram.
- **`AulePoliBotGitHub.py`**: versione standalone precedente di AuleBot (mantenuta per riferimento/compatibilità).

---

## Struttura del Progetto

```text
TelegramBot/
├── main_hub.py                 # Entry point: avvia AuleBot + AppuntiBot in parallelo
├── requirements.txt            # Dipendenze Python
├── AulePoliBotGitHub.py        # Versione standalone legacy di AuleBot
├── aule_bot/
│   ├── logic.py                # Handler comandi e bottoni inline di AuleBot
│   ├── scraper.py              # Scraper della pagina mobile SWAS PoliTo
│   ├── utils.py                # Caricamento prese e formattazione HTML dei nomi aula
│   ├── mappe.py                # Mapping aule -> link Google Maps dei padiglioni
│   ├── aule_prese.json         # Elenco delle aule con prese elettriche
│   ├── crawlerAule.py          # Script locale (Selenium) per aggiornare aule_prese.json
│   └── testo_help.txt
├── appunti_bot/
│   ├── logic.py                # Router e menu interattivo di AppuntiBot
│   ├── content.py              # Catalogo materie, prezzi, descrizioni e demo
│   ├── utils.py                # Invio riepilogo ordini all'admin
│   ├── files/                  # PDF demo delle materie
│   └── materie/                # Moduli specifici per ogni materia
└── oracle_logic/
    └── oracle_cloud_worker.py  # Worker opzionale per creazione VM su Oracle Cloud
```

---

## Requisiti e Installazione

- **Python 3.10+**

1. Clona la repository ed entra nella cartella del progetto:
   ```bash
   git clone <url-repository>
   cd TelegramBot
   ```

2. (Consigliato) Crea e attiva un ambiente virtuale:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Installa le dipendenze:
   ```bash
   pip install -r requirements.txt
   ```

---

## Configurazione (`.env`)

`main_hub.py` carica automaticamente le variabili d'ambiente dal file `.env` situato nella stessa directory dello script.

Crea un file `.env` nella root del progetto con le seguenti variabili:

```env
# Token Telegram dei bot
ROOMS_BOT=inserisci_token_aule_bot
APPUNTI_BOT=inserisci_token_appunti_bot

# Chat ID Telegram dell'amministratore (usato per /suggest e notifiche ordini)
ADMIN_ID=inserisci_tuo_chat_id
```

| Variabile | Obbligatoria | Descrizione |
| --- | --- | --- |
| `ROOMS_BOT` | Sì | Token BotFather di **AuleBot**. |
| `APPUNTI_BOT` | Sì (se usato in `main_hub.py`) | Token BotFather di **AppuntiBot**. |
| `ADMIN_ID` | Consigliata | Chat ID Telegram dell'admin per ricevere `/suggest` e ordini appunti. |
| `USEFUL_BOT` / `OCI_*` | Solo se attivo Oracle Worker | Variabili per avvisi Telegram e credenziali OCI (`OCI_USER_ID`, `OCI_TENANCY_ID`, `OCI_FINGERPRINT`, `OCI_REGION`, `OCI_COMPARTMENT_ID`, `OCI_SUBNET_ID`, `OCI_IMAGE_ID`, `OCI_SSH_PUBLIC_KEY`) più `/etc/secrets/oci_key.pem`, necessarie solo se si decommenta `oracle_cloud_worker` in `main_hub.py`. |

---

## Avvio

Avvia l'hub completo con:

```bash
python main_hub.py
```

All'avvio vedrai in console la configurazione e il polling parallelo di `AuleBot` e `AppuntiBot`.

---

## Aggiornamento `aule_prese.json` (solo uso locale)

Lo script `aule_bot/crawlerAule.py` permette di rigenerare `aule_bot/aule_prese.json` da qualsiasi directory senza spostarsi nella cartella `aule_bot/` (salva automaticamente il file accanto a sé).

Richiede Google Chrome e due dipendenze extra solo in locale (non incluse in `requirements.txt` per mantenere leggero il deploy su server):

```bash
pip install selenium webdriver-manager
python aule_bot/crawlerAule.py
```

Segui le istruzioni interattive nel terminale (selezione di una domenica su Polibero e invio per avviare l'estrazione) e poi fai commit del file `aule_bot/aule_prese.json` aggiornato.
