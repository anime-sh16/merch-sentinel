import os
import json
import requests
import hashlib
import time
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from urllib.parse import urlparse
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from playwright.sync_api import sync_playwright
from src.logger import logger
from src.config import DECOMPOSE_TAGS, GEMINI_MODEL, GEMINI_TEMP

load_dotenv()

SITE_PROFILES = {
    "shop.dreamville.com": {
        "strategy": "shopify_json",
    },
    "www.thefalloff.com": {
        "strategy": "browser_dynamic",
        "selectors": ["body"], 
    }
}


class MerchResponse(BaseModel):
    is_drop: bool = Field(description="Is there a drop for the J. Cole's 'The Fall Off' album clothing merch?")
    name: str = Field(description="Name of the merchandise if there is a drop.")
    reason: str = Field(description="Reason yo think it is the relevant drop.")

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not found in environment.")
        return None
    return genai.Client(api_key=api_key)

def fetch_with_browser(url):
    """
    Launches a headless browser to handle lazy loading.
    Scrolls down to trigger content load.
    """
    logger.info(f"🎭 Launching Headless Browser for {url}...")
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Set viewport
            page.set_viewport_size({"width": 1280, "height": 800})
            page.goto(url, timeout=30000, wait_until="networkidle")
            
            # Scroll down
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2) # Give the JS a moment to fetch data
            
            # Extract content
            content = page.content()
            browser.close()
            
            # Clean up
            soup = BeautifulSoup(content, "html.parser")
            for tag in soup(DECOMPOSE_TAGS):
                tag.decompose()
                
            return soup.get_text(separator="\n", strip=True)
            
    except Exception as e:
        logger.error(f"❌ Browser Error: {e}")
        return None

def fetch_shopify_json(base_url, limit=250):
    """
    Fetches product data directly from Shopify's hidden API.
    Returns a clean string summary of available products.
    """
    if "www.shop.dreamville.com" in base_url:
        base_url = base_url.replace("www.shop", "shop")
        
    api_url = f"{base_url.rstrip('/')}/products.json?limit={limit}"
    logger.info(f"🕵️ Intercepting API: {api_url}")
    
    try:
        ua = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        r = requests.get(api_url, timeout=10, headers={"User-Agent": ua})
        r.raise_for_status()
        data = r.json()
        
        products_summary = []
        for product in data.get('products', []):
            title = product.get('title', 'Unknown')
            published_at = product.get('published_at', '')
            product_type = product.get('product_type', '')
            tags = product.get('tags', [])
            variants = product.get('variants', [])
            if variants:
                price = variants[0].get('price', " - ")
            
            summary = f"PRODUCT: {title} | RELEASED: {published_at} | PRODUCT TYPE: {product_type} | PRICE: {price} | TAGS: {', '.join(tags)}"
            products_summary.append(summary)
            
        return "\n".join(products_summary)
        
    except Exception as e:
        logger.warning(f"⚠️ Shopify JSON failed ({e})")
        return None

def fetch_and_canonicalize(url):
    """
    Universal content extractor for MerchSentinel.
    """
    
    try:
        profile_key = urlparse(url).netloc
        profile = SITE_PROFILES.get(profile_key, {})
        
        clean_text = ""
        strategy = profile.get("strategy")
        
        # STRATEGY 1: SHOPIFY JSON
        if strategy == "shopify_json":
            base_url = f"{urlparse(url).scheme}://{profile_key}"
            clean_text = fetch_shopify_json(base_url)
        
        # STRATEGY 2: BROWSER (For Lazy Loading)
        elif strategy == "browser_dynamic":
            clean_text = fetch_with_browser(url)
            
        # STRATEGY 3: HTML
        else:
            ua = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/237.84.2.178 Safari/537.36"
            
            response = requests.get(url, headers={"User-Agent": ua}, timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")

            # Remove noise
            for tag in soup(DECOMPOSE_TAGS):
                tag.decompose()

            clean_text = soup.get_text(separator="\n", strip=True)
        
        if not clean_text:
            return None, None

        # --- Hash ---
        content_hash = hashlib.md5(clean_text.encode("utf-8")).hexdigest()
        return clean_text.strip(), content_hash

    except Exception as e:
        logger.error(f"[Fetcher] Error fetching {url}: {e}")
        return None, None

def get_gemini_response(sys_inst, content):
    """
    Send text to gemini api.
    """
    
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=content,
            config=types.GenerateContentConfig(
                system_instruction=sys_inst,
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=MerchResponse,
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            )
        )
        return response.parsed.model_dump()
    except Exception as e:
        print(f"Error getting Gemini response: {e}")
        return None

def analyze_with_llm(text, site):
    """
    Analyze text with LLM.
    """
    logger.info(f"Analyzing with Gemini about {site} with {GEMINI_MODEL}...")
    
    client = get_gemini_client()
    if not client:
        return None
    
    prompt = f"""You are a shopping assistant monitoring a website.
    Your Goal: Determine if OFFICIAL CLOTHING, especially Tees and Hoodies, merchandise for J. Cole's new album 'The Fall Off' is available to buy. Ignore the other Dreamville and partner merchandise.
    
    Rules:
    - Ignore "Coming Soon", "Sign up", or "Digital Album".
    - Look for "Add to Cart", prices, or "Sold Out" (which implies it WAS there).
    - Return ONLY a JSON object. Do not write any other text.
    
    JSON Format:
    {{
        "is_drop": true/false,
        "name": "name of the merchandise",
        "reason": "short explanation why you think this item is the item you're looking for."
    }}
    """
    
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=text,
            config=types.GenerateContentConfig(
                system_instruction=prompt,
                temperature=0.2,
                response_mime_type="application/json",
                response_schema=MerchResponse,
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            )
        )
            
        return response.parsed.model_dump()
       
    except Exception as e:
        logger.error(f"Error generating response from gemini: {e}")
        return {
            "is_drop": False,
            "name": "N/A",
            "reason": "Error generating response from gemini API"
        }

def send_discord_alert(site_name, url, item_name, reason):
    """
    Send a Discord alert.
    """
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