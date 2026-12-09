import asyncio
import os
from dotenv import load_dotenv

# Calcola dinamicamente la cartella esatta in cui si trova questo file (main_hub.py)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Unisce la cartella al nome del file .env
percorso_env = os.path.join(BASE_DIR, '.env')

# Carica le variabili
load_dotenv(percorso_env)

# Importiamo la logica del tuo bot dalla cartella
from aule_bot import logic as aule_logic
# Quando avrai il secondo bot, lo importerai così:
from appunti_bot import logic as appunti_logic

# Importiamo il worker separato per Oracle Cloud
#from oracle_logic.oracle_cloud_worker import oracle_cloud_worker


# --- FUNZIONE PRINCIPALE ---
async def main():
    # 1. Configura i bot
    print("🤖 Configuro AuleBot...")
    bot_aule = aule_logic.setup_bot()
    
    if not bot_aule:
        print("❌ Impossibile avviare AuleBot (Token?)")
        return

    print("📚 Configuro AppuntiBot...")
    bot_appunti = appunti_logic.setup_bot()
    
    # 3. Avvia i bot in parallelo
    # Usiamo il Context Manager per gestire start/stop pulito
    async with bot_aule, bot_appunti: #<-- aggiungi qui il secondo bot
        
        print("🚀 Avvio Polling AuleBot...")
        
        await bot_aule.start()
        await bot_aule.updater.start_polling()
        
        await bot_appunti.start()
        await bot_appunti.updater.start_polling()


        print("🔄 Avvio aggiornamento cache aule in background...")
        cache_task = asyncio.create_task(aule_logic.avvia_cache_background())

        # Inietta il task Oracle nell'Event Loop
        #print("☁️ Avvio worker Oracle in background...")
        # NOTA: Ora lanciamo la funzione senza passarle bot_aule!
        #asyncio.create_task(oracle_cloud_worker())

        
        print("✅ SISTEMA ONLINE! Premi Ctrl+C per fermare.")
        
        # Mantiene lo script vivo per sempre
        try:
            await asyncio.Event().wait()
        finally:
            cache_task.cancel()
            await asyncio.gather(cache_task, return_exceptions=True)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
