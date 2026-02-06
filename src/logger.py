import logging
import sys

def setup_logger(name="MerchSentinel"):
    logger = logging.getLogger(name)
    
    # Prevent duplicate logs if handler already exists
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        
        # Create console handler (Standard Output)
        handler = logging.StreamHandler(sys.stdout)
        
        # Format: [Time] [Level] [Message]
        # AWS CloudWatch adds its own timestamp, but this helps for local runs
        formatter = logging.Formatter(
            '[%(asctime)s] %(levelname)s: %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    return logger

# Create a singleton instance to import elsewhere
logger = setup_logger()