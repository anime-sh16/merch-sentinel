from dotenv import load_dotenv

from src.core_logic import fetch_and_canonicalize, analyze_with_llm, send_discord_alert
from src.state_manager import get_last_state, save_state

load_dotenv()

# --- CONFIGURATION ---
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

def main_logic():
    """Core execution loop used by both Local and Cloud runtimes."""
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
            print(f"💤 No change detected since {last_checked}.")
            continue 
            
        print(f"⚡ CHANGE DETECTED! (Old: {str(last_hash)[:8]}... -> New: {current_hash[:8]}...)")
        
        # 3. INTELLIGENCE CHECK
        result = analyze_with_llm(current_text, name)
        
        if result and result.get('is_drop'):
            print(f"🚨 DROP CONFIRMED: {result['name']}")
            send_discord_alert(name, url, result['name'], result['reason'])
        else:
            reason = result.get('reason') if result else "AI Error"
            print(f"False Alarm: {reason}")
            
        # 4. UPDATE MEMORY
        save_state(url, current_hash)

# --- AWS LAMBDA HANDLER ---
def lambda_handler(event, context):
    """Entry point for AWS Lambda."""
    print("⚡ Lambda Triggered")
    main_logic()
    return {
        'statusCode': 200,
        'body': 'Check Complete'
    }

# --- LOCAL EXECUTION ---
if __name__ == "__main__":
    main_logic()