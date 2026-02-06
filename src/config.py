import os
import json

# --- AI SETTINGS ---
GEMINI_MODEL = os.getenv("GEMINI_MODEL_NAME", "gemini-2.5-flash")
GEMINI_TEMP = 0.1

# --- MONITORING TARGETS ---
# Default targets if not set in Environment Variables
DEFAULT_MONITORS = [
    {
        "name": "Dreamville Shop",
        "url": "https://shop.dreamville.com/collections/t-shirts",
        "strategy": "shopify_json"
    },
    {
        "name": "The Fall Off Landing",
        "url": "https://www.thefalloff.com/physical",
        "strategy": "browser_dynamic"
    }
]

def get_monitors():
    """
    Loads monitors from Env Var (JSON string) or falls back to default.
    Allows changing targets via AWS Lambda Console without redeploying.
    """
    env_monitors = os.getenv("MONITORS_CONFIG")
    if env_monitors:
        try:
            return json.loads(env_monitors)
        except json.JSONDecodeError:
            print("⚠️ Error parsing MONITORS_CONFIG env var. Using default.")
            
    return DEFAULT_MONITORS

# --- CONSTANTS ---
DECOMPOSE_TAGS = ["script", "style", "meta", "noscript", "footer", "header", "nav", "form", "input"]


import os
import requests
import hashlib
import time
from bs4 import BeautifulSoup
from urllib.parse import urlparse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from playwright.sync_api import sync_playwright

# NEW IMPORTS
from src.logger import logger
from src.config import DECOMPOSE_TAGS, GEMINI_MODEL, GEMINI_TEMP

# Define Site Profiles based on strategies
# (We keep site-specific scraping rules here as they are logic, not just config)
SITE_PROFILES = {
    "shop.dreamville.com": {"strategy": "shopify_json"},
    "www.thefalloff.com": {"strategy": "browser_dynamic", "selectors": ["body"]}
}

class MerchResponse(BaseModel):
    is_drop: bool = Field(description="Is there a drop for J. Cole's 'The Fall Off' album clothing merch?")
    name: str = Field(description="Name of the merchandise if there is a drop.")
    reason: str = Field(description="Reason you think it is the relevant drop.")

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not found in environment.")
        return None
    return genai.Client(api_key=api_key)

def fetch_with_browser(url):
    logger.info(f"🎭 Launching Headless Browser for {url}...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(url, timeout=30000, wait_until="networkidle")
            
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2) 
            
            content = page.content()
            browser.close()
            
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(DECOMPOSE_TAGS):
                tag.decompose()
                
            return soup.get_text(separator="\n", strip=True)
            
    except Exception as e:
        logger.error(f"Browser Error: {e}")
        return None

def fetch_shopify_json(base_url):
    if "www.shop.dreamville.com" in base_url:
        base_url = base_url.replace("www.shop", "shop")

    api_url = f"{base_url.rstrip('/')}/products.json?limit=250"
    logger.info(f"🕵️ Intercepting API: {api_url}")
    
    try:
        ua = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36..."
        r = requests.get(api_url, timeout=10, headers={"User-Agent": ua})
        r.raise_for_status()
        data = r.json()
        
        products_summary = []
        for product in data.get('products', []):
            title = product.get('title', 'Unknown')
            published_at = product.get('published_at', '')
            
            variants = product.get('variants', [])
            price = variants[0].get('price', "-") if variants else "-"
            
            summary = f"PRODUCT: {title} | RELEASED: {published_at} | PRICE: {price}"
            products_summary.append(summary)
            
        return "\n".join(products_summary)
        
    except Exception as e:
        logger.warning(f"Shopify JSON failed ({e})")
        return None

def fetch_and_canonicalize(url):
    try:
        domain = urlparse(url).netloc
        profile_key = domain if domain in SITE_PROFILES else f"www.{domain}"
        profile = SITE_PROFILES.get(profile_key, {})
        strategy = profile.get("strategy")
        
        clean_text = ""

        if strategy == "shopify_json":
            base_url = f"{urlparse(url).scheme}://{domain}"
            clean_text = fetch_shopify_json(base_url)
        elif strategy == "browser_dynamic":
            clean_text = fetch_with_browser(url)
        else:
            # Fallback
            response = requests.get(url, timeout=15)
            soup = BeautifulSoup(response.text, "html.parser")
            clean_text = soup.get_text(separator="\n", strip=True)

        if not clean_text:
            return None, None

        content_hash = hashlib.md5(clean_text.encode("utf-8")).hexdigest()
        return clean_text.strip(), content_hash

    except Exception as e:
        logger.error(f"Error processing {url}: {e}")
        return None, None

def analyze_with_llm(text, site_name):
    logger.info(f"🧠 Analyzing {site_name} with {GEMINI_MODEL}...")
    
    client = get_gemini_client()
    if not client:
        return None

    prompt = f"""You are a shopping assistant monitoring a website.
    Your Goal: Determine if OFFICIAL CLOTHING (Tees, Hoodies, Caps) for J. Cole's album 'The Fall Off' is available.
    JSON Format: {{"is_drop": true/false, "name": "Item Name", "reason": "Why"}}
    """
    
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[prompt, text[:15000]],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=MerchResponse,
                temperature=GEMINI_TEMP,
            )
        )
        return response.parsed.model_dump()
    except Exception as e:
        logger.error(f"AI Error: {e}")
        return None

def send_discord_alert(site_name, url, item_name, reason):
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        logger.error("DISCORD_WEBHOOK_URL not set.")
        return

    data = {
        "content": f"🚨 **MERCH DROP CONFIRMED** 🚨\n\n**Site:** {site_name}\n**Item:** {item_name}\n**Reason:** {reason}\n**Link:** {url} \n\n@everyone"
    }
    
    try:
        requests.post(webhook_url, json=data)
        logger.info("✅ Discord alert sent.")
    except Exception as e:
        logger.error(f"Discord Error: {e}")