# **A Serverless, AI-Powered Merchandise Drop Detector.**  

**⚠️ DISCLAIMER:** 
```
This project is for educational and personal use only. It was built purely out of curiosity as a fan of J. Cole, to explore how serverless AI systems can detect online merchandise drops using ethical and lightweight web automation.
It does not perform any checkout, purchasing, or large-scale scraping, and it always respects each website’s robots.txt or stated policies.
Some sites (such as Shopify stores) explicitly restrict automated purchasing — this project only reads publicly visible pages for learning purposes.
Please use responsibly and within the terms of each website.
```

## **💡 What is this?**

This is an autonomous bot that monitors e-commerce websites for specific product drops (e.g., J. Cole's "The Fall Off" merch) in this case.

It extracts the information form a shopinf page and a landing page, extracts information and uses gemini to decide if the target product is released or not. If it decides that the target product is available for purchase online, it sends a notification on discord using a webhook.

NOTE: Since, this was made in a hurry, it is limited to searching on the preconfigured sites only. Also, it doesnt check the availability, instead just checks if the product is mentioned on the site or not.

### **Key Features**

* Runs 24/7 on **AWS Lambda** (Free Tier eligible) via EventBridge scheduler.  
* Uses **Gemini 2.5 Flash** to analyze page content and determine if a "Drop" is related to the target or not.  
* Uses **Headless Chrome (Playwright)** with custom flags (User-Agent rotation, webdriver removal) to bypass basic bot detection and avoid partial content due to lazy loading.  
* Uses **DynamoDB** to track state (hashes), and call llm only when a change of site content is detected.  
* Built with **Docker** to package complex dependencies (Chromium) for AWS.

## **🛠️ Architecture**

* **Runtime:** Python 3.12 (AWS Lambda Container Image)  
* **Browser:** Playwright (Headless Chromium)  
* **AI:** Google Gemini 2.5 Flash  
* **Database:** Amazon DynamoDB (On-Demand)  
* **Notifications:** Discord Webhooks  
* **Infrastructure:** AWS ECR (Registry), EventBridge (Scheduler)

## **🚀 Local Setup**

### Dependencies

- Python 3.12+
- Playwright (Chromium)
- Google Gemini API
- AWS Services (Lambda, DynamoDB, ECR, EventBridge)
- Discord Webhook

See `pyproject.toml` for complete Python dependencies.
### **2. Installation**

Clone the repo and install dependencies using uv:  
```bash 
git clone [https://github.com/yourusername/merch-sentinel.git](https://github.com/yourusername/merch-sentinel.git)  
cd merch-sentinel
```
Install dependencies 
```bash
uv sync
```
Install Playwright browsers for local use
```bash
uv run playwright install chromium
```

### **3. Environment Variables**

use environment variables based on the example file `.env.example`.

### **4. Run Locally**

To test the scraper on your machine:  
```bash
uv run main.py
```

## ☁️ Deployment Guide (AWS Lambda)

This project is deployed as a **Docker Container** on AWS Lambda to handle the custom browser dependencies (Chromium).

### Prerequisites

- AWS CLI configured with appropriate credentials (`aws configure`)
- Docker installed and running
- An AWS account with permissions for Lambda, ECR, DynamoDB, and EventBridge

### 1. Create DynamoDB Table
create table in DynamoDb with partition key `url`
```bash
# Create table
aws dynamodb create-table \
    --table-name merch-sentinel-state \
    --attribute-definitions AttributeName=url,AttributeType=S \
    --key-schema AttributeName=url,KeyType=HASH \
    --billing-mode PAY_PER_REQUEST \
    --region ap-northeast-1
```

### 2. Create ECR Repository
```bash
# Create repository
aws ecr create-repository \
    --repository-name merch-sentinel \
    --region ap-northeast-1

# Get login credentials
aws ecr get-login-password --region ap-northeast-1 | \
    docker login --username AWS --password-stdin [YOUR_AWS_ACCOUNT_ID].dkr.ecr.ap-northeast-1.amazonaws.com
```

### 3. Build and Push Docker Image

**⚠️ Important for Apple Silicon (M1/M2/M3) Users:**

AWS Lambda runs on x86_64 architecture. You must build for the correct platform:
```bash
# Get your ECR URI (format: [ACCOUNT_ID].dkr.ecr.[REGION].amazonaws.com/merch-sentinel)
ECR_URI=[YOUR_ECR_URI]

# Build for Linux AMD64 architecture
docker build \
    --provenance=false \
    --platform linux/amd64 \
    -t $ECR_URI:latest .

# Push to ECR
docker push $ECR_URI:latest
```

**Why these flags?**
- `--platform linux/amd64`: Ensures x86_64 compatibility (AWS Lambda requirement)
- `--provenance=false`: Removes attestation metadata that Lambda doesn't support

### 4. Create Lambda Function
```bash
aws lambda create-function \
    --function-name merch-sentinel \
    --package-type Image \
    --code ImageUri=$ECR_URI:latest \
    --role arn:aws:iam::[YOUR_ACCOUNT_ID]:role/lambda-execution-role \
    --timeout 60 \
    --memory-size 2048 \
    --architectures x86_64 \
    --region ap-northeast-1
```

### 5. Configure Lambda Environment Variables

In the AWS Lambda Console, add these environment variables:
```
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL_NAME=gemini-2.5-flash
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/...
TABLE_NAME=merch-sentinel-state
```

Or via CLI:
```bash
aws lambda update-function-configuration \
    --function-name merch-sentinel \
    --environment Variables="{
        GEMINI_API_KEY=your_key,
        DISCORD_WEBHOOK_URL=your_webhook,
        TABLE_NAME=merch-sentinel-state,
        AWS_DEFAULT_REGION=ap-northeast-1
    }"
```

### 6. Set Up EventBridge Scheduler

Create a schedule to run every 5 minutes:
```bash
# This requires EventBridge Scheduler permissions
# Or do it manually in AWS Console: EventBridge > Schedules > Create schedule
```

**Via Console:**
1. Go to Amazon EventBridge > Schedules
2. Create schedule: `rate(5 minutes)`
3. Target: Lambda function `merch-sentinel`

### Updating the Function

When you make code changes and push:
```bash
# Rebuild image
docker build --provenance=false --platform linux/amd64 -t $ECR_URI:latest .

# Push to ECR
docker push $ECR_URI:latest

# Update Lambda to use new image
aws lambda update-function-code \
    --function-name merch-sentinel \
    --image-uri $ECR_URI:latest
```

### Monitoring

- **Logs**: CloudWatch Logs → `/aws/lambda/merch-sentinel`
- **Metrics**: Lambda Console → Monitor tab
- **Discord**: Check your webhook channel for alerts

### Cost Optimization Tips

- Use `PAY_PER_REQUEST` for DynamoDB (no idle costs)
- Set Lambda reserved concurrency to 1 (prevents runaway costs)
- Monitor CloudWatch metrics for unexpected spikes

## **🤝 Contribution & License**

This project is open-source under the **MIT License**. Feel free to fork it, adapt the logic for other sites, or improve the anti-bot evasion techniques.  
Happy Hunting! 🎯