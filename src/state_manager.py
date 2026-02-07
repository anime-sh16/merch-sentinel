import boto3
import os
from botocore.exceptions import ClientError
from datetime import datetime
from dotenv import load_dotenv
from src.logger import logger

load_dotenv()

# Initialize DynamoDB
dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_DEFAULT_REGION'))
TABLE_NAME = os.getenv("TABLE_NAME")

def get_dynamo_resource():
    region = os.getenv('AWS_DEFAULT_REGION', 'ap-northeast-1')
    return boto3.resource('dynamodb', region_name=region)

def get_last_state(url):
    """
    Retrieves the last known hash.
    Returns: (hash_string, last_checked_timestamp)
    """
    try:
        dynamodb = get_dynamo_resource()
        table = dynamodb.Table(TABLE_NAME)
        response = table.get_item(Key={'url': url})
        item = response.get('Item')
        
        if item:
            return item.get('content_hash'), item.get('last_checked')
        return None, None
        
    except ClientError as e:
        logger.error(f"❌ DynamoDB Read Error: {e.response['Error']['Message']}")
        return None, None
    except Exception as e:
        logger.error(f"❌ DB Connection Error: {e}")
        return None, None

def save_state(url, content_hash):
    """Updates the hash for a URL."""
    try:
        dynamodb = get_dynamo_resource()
        table = dynamodb.Table(TABLE_NAME)
        table.put_item(
            Item={
                'url': url,
                'content_hash': content_hash,
                'last_checked': datetime.now().isoformat()
            }
        )
        logger.info(f"State saved for {url}")
    except ClientError as e:
        logger.error(f"❌ DynamoDB Write Error: {e.response['Error']['Message']}")