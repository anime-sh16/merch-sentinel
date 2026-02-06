import boto3
import os
from botocore.exceptions import ClientError
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_DEFAULT_REGION'))
TABLE_NAME = "MerchSentinelState"

def get_last_state(url):
    """Returns: (hash_string, last_checked_timestamp) or (None, None)"""
    table = dynamodb.Table(TABLE_NAME)
    try:
        response = table.get_item(Key={'url': url})
        item = response.get('Item')
        if item:
            return item.get('content_hash'), item.get('last_checked')
        return None, None
    except ClientError as e:
        print(f"❌ DynamoDB Error: {e.response['Error']['Message']}")
        return None, None

def save_state(url, content_hash):
    """Updates the hash for a URL."""
    table = dynamodb.Table(TABLE_NAME)
    try:
        table.put_item(
            Item={
                'url': url,
                'content_hash': content_hash,
                'last_checked': datetime.now().isoformat()
            }
        )
        print(f"💾 State saved for {url}")
    except ClientError as e:
        print(f"❌ Failed to save state: {e.response['Error']['Message']}")