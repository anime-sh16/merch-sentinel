# MerchSentinel 🕵️‍♂️

An intelligent, serverless surveillance agent designed to detect "shadow drops" of J. Cole's *The Fall Off* merchandise.

## Features
- **Hybrid Scraping:** Uses Shopify API interception and Headless Browser (Playwright) to handle both static and lazy-loaded sites.
- **AI Analysis:** Uses Gemini 1.5 Flash to semantically analyze page content (avoiding false positives from privacy policy updates).
- **State Management:** Uses AWS DynamoDB to track site state and ensure alerts are only sent once per change.
- **Alerting:** Real-time Discord notifications.

## Stack
- **Python 3.11.14**
- **AWS:** Lambda (Docker), DynamoDB, ECR, EventBridge
- **AI:** Google Gemini 1.5 Flash
- **Browser:** Microsoft Playwright (Chromium)

## Local Setup
1. `uv sync`
2. `uv run playwright install chromium`
3. Configure `.env` with API Keys.
4. Run: `uv run python -m src.main`