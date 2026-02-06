import os
from dotenv import load_dotenv
from core_logic import fetch_and_canonicalize, analyze_with_llm, send_discord_alert
from state_manager import get_last_state, save_state

load_dotenv()

# CONFIGURATION
MONITORS = [
    {
        "name": "Dreamville Shop",
        "url": "https://shop.dreamville.com/collections/t-shirts" 
    },
    {
        "name": "The Fall Off Landing",
        "url": "https://www.thefalloff.com/physical"
    }
]

def run_check():
    print(f"🚀 MerchSentinel starting scan...")
    
    for target in MONITORS:
        url = target['url']
        name = target['name']
        
        print(f"\n--- 🔍 Checking {name} ---")
        
        # 1. FETCH
        current_text, current_hash = fetch_and_canonicalize(url)
        
        if not current_text:
            print("⚠️ Skipping (Fetch Failed)")
            continue

        # 2. MEMORY CHECK
        last_hash, last_checked = get_last_state(url)
        
        if current_hash == last_hash:
            print(f"💤 No change detected since {last_checked}. Sleeping.")
            continue 
            
        print(f"⚡ CHANGE DETECTED! (Old: {str(last_hash)[:8]}... -> New: {current_hash[:8]}...)")
        
        # 3. MERCH DROP CHECK
        result = analyze_with_llm(current_text, name)
        
        if result and result.get('is_drop'):
            print(f"🚨 DROP CONFIRMED: {result['name']}")
            send_discord_alert(name, url, result['name'], result['reason'])
        else:
            print(f"False Alarm: {result.get('reason')}")
            
        # 4. UPDATE MEMORY
        save_state(url, current_hash)

if __name__ == "__main__":
    run_check()