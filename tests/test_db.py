import boto3
import os
from dotenv import load_dotenv

load_dotenv()

# Setup client
dynamodb = boto3.resource('dynamodb', region_name=os.getenv('AWS_DEFAULT_REGION'))
table_name = "MerchSentinelState"

print(f"🔌 Connecting to DynamoDB in {os.getenv('AWS_DEFAULT_REGION')}...")

try:
    # Try to create the table if it doesn't exist (Just to test permissions)
    table = dynamodb.Table(table_name)
    print(f"✅ Connection Successful! Table status: {table.table_status}")
    
    # Try a quick write
    table.put_item(Item={'url': 'test-connection', 'status': 'working'})
    print(f"✅ Write Successful!")
    
    # Clean up
    table.delete_item(Key={'url': 'test-connection'})
    print(f"✅ Delete Successful!")

except Exception as e:
    print(f"❌ Error: {e}")