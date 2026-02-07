import logging
from dotenv import load_dotenv

# Import your custom logger to keep logs consistent
from src.logger import logger 
from src.core_logic import fetch_and_canonicalize, analyze_with_llm, send_discord_alert
from src.config import get_monitors, validate_config
from src.state_manager import get_last_state, save_state

load_dotenv()

MONITORS = get_monitors()

def main_logic():
    """Core execution loop used by both Local and Cloud runtimes."""
    logger.info("MerchSentinel starting scan...")
    
    for target in MONITORS:
        url = target['url']
        name = target['name']
        
        try:
            logger.info(f"--- Checking {name} ---")
            
            # 1. FETCH
            current_text, current_hash = fetch_and_canonicalize(url)
            
            if not current_text:
                logger.warning(f"Skipping {name} (Fetch Failed)")
                continue

            # 2. MEMORY CHECK
            last_hash, last_checked = get_last_state(url)
            
            if current_hash == last_hash:
                logger.info(f"No change detected for {name} since {last_checked}.")
                continue 
                
            logger.info(f"CHANGE DETECTED for {name}! (Old: {str(last_hash)[:8]}... -> New: {current_hash[:8]}...)")
            
            # 3. INTELLIGENCE CHECK
            result = analyze_with_llm(current_text, name)
            
            if result and result.get('is_drop'):
                logger.info(f"DROP CONFIRMED: {result['name']}")
                send_discord_alert(name, url, result['name'], result['reason'])
            else:
                reason = result.get('reason') if result else "AI Error"
                logger.info(f"False Alarm: {reason}")
                
            # 4. UPDATE MEMORY
            save_state(url, current_hash)
            
        except Exception as e:
            # If one site fails, log it and KEEP GOING to the next site
            logger.error(f"❌ CRITICAL ERROR checking {name}: {str(e)}", exc_info=True)

# --- AWS LAMBDA HANDLER ---
def lambda_handler(event, context):
    """Entry point for AWS Lambda."""
    
    logger.info("Checking for the environment variables...")
    validate_config()
    
    try:
        logger.info("⚡ Lambda Triggered")
        main_logic()
        return {
            'statusCode': 200,
            'body': 'Check Complete'
        }
    except Exception as e:
        logger.error(f"❌ Execution Error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': f'Execution Error: {str(e)}'
        }

# --- LOCAL EXECUTION ---
if __name__ == "__main__":
    main_logic()