import os
import time
import json
import re
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PATH = os.path.join(BASE_DIR, "aule_prese.json")


def trova_aule_con_prese():
    print("🚀 Avvio il browser automatico (Versione Aspiratutto)...")
    
    options = webdriver.ChromeOptions()
    # options.add_argument("--headless") 
    
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.set_window_size(1920, 1080)
    
    nomi_aule_finali = []

    try:
        print("🌐 Vado su Polibero...")
        driver.get("https://polibero.alpify.me/")
        
        # --- PAUSA STRATEGICA ---
        print("\n" + "="*50)
        print("🛑 PAUSA MANUALE!")
        print("1. Vai su Chrome.")
        print("2. Clicca sul CALENDARIO e scegli una DOMENICA.")
        print("3. Assicurati che 'rooms found' sia alto (> 100).")
        input("👉 Premi INVIO qui quando sei pronto...")
        print("="*50 + "\n")
        # ------------------------

        wait = WebDriverWait(driver, 15)
        
        # 1. Click "All Rooms"
        try:
            btn_all_rooms = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'All Rooms')]")))
            btn_all_rooms.click()
            print("✅ Cliccato 'All Rooms'")
        except:
            print("⚠️ 'All Rooms' non trovato, proseguo...")

        time.sleep(2) 
        
        # 2. Filtro Prese
        print("🔌 Attivo filtro prese...")
        try:
            checkbox = driver.find_element(By.ID, "powerSockets")
            driver.execute_script("arguments[0].click();", checkbox)
            print("✅ Filtro attivato.")
        except:
            print("❌ Errore filtro prese!")
            return

        time.sleep(3)
        
        # 3. SCROLLING (Aggressivo)
        print("📜 Scrollo tutto...")
        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1.5)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
        
        # 4. ESTRAZIONE "ASPIRATUTTO"
        print("👀 Analizzo tutto il testo della pagina...")
        
        # Prendiamo TUTTI gli elementi che contengono testo
        elementi_testo = driver.find_elements(By.XPATH, "//*[text()]")
        
        count_debug = 0
        for el in elementi_testo:
            txt = el.text.strip()
            
            # --- FILTRO INTELLIGENTE ---
            # Un'aula del polito di solito:
            # - È corta (meno di 10 caratteri)
            # - NON contiene parole come "Search", "Rooms", "Time", "Reset"
            # - Contiene almeno un numero O è "Sala ..." O è "Agorà"
            
            if not txt:
                continue
            if len(txt) > 12:
                continue # Aula troppo lunga = frase inutile
            
            parole_vietate = ["Search", "Reset", "Time", "Rooms", "Found", "Any", "sockets", "Power", "Available", "Campus", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"]
            if any(p in txt for p in parole_vietate): 
                continue

            # Deve contenere un numero (es "12A") O iniziare con "Aula" O essere speciale
            if any(c.isdigit() for c in txt) or "Aula" in txt or "Sala" in txt or "Agorà" in txt or "LAIB" in txt:
                nomi_aule_finali.append(txt)
                count_debug += 1

        print(f"🔍 Analizzati {len(elementi_testo)} elementi, trovati {count_debug} possibili candidati.")
        
        # Pulizia finale (Set rimuove i duplicati)
        nomi_aule_finali = list(set(nomi_aule_finali))
        nomi_aule_finali.sort()
        
        print(f"✅ LISTA PULITA: {len(nomi_aule_finali)} aule.")
        print(f"Esempio: {nomi_aule_finali[:10]}...")
        
        # 5. Salvataggio
        if len(nomi_aule_finali) > 0:
            with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
                json.dump(nomi_aule_finali, f, indent=4, ensure_ascii=False)
            print(f"💾 Salvato in '{OUTPUT_PATH}'!")
        else:
            print("❌ Ancora 0 aule trovate. C'è qualcosa che non va nel filtro.")

    except Exception as e:
        print(f"❌ Errore: {e}")
    finally:
        print("Chiudo...")
        driver.quit()

if __name__ == "__main__":
    trova_aule_con_prese()
