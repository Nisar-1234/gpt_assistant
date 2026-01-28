#!/usr/bin/env python3
"""
Bedrock Connection Test Script
-------------------------------
Tests connectivity to AWS Bedrock Claude 3.5 Sonnet API.
"""

import os
import logging
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('test_bedrock.log')
    ]
)
logger = logging.getLogger(__name__)

def test_bedrock_connection():
    """Test Bedrock API connection and basic functionality"""
    try:
        logger.info("Starting Bedrock connection test...")
        
        # Load environment variables
        dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
        if os.path.exists(dotenv_path):
            load_dotenv(dotenv_path)
        else:
            # Try to load from fastapi or streamlit directories
            fastapi_dotenv = os.path.join(os.path.dirname(__file__), 'fastapi', '.env')
            streamlit_dotenv = os.path.join(os.path.dirname(__file__), 'streamlit', '.env')
            
            if os.path.exists(fastapi_dotenv):
                load_dotenv(fastapi_dotenv)
            elif os.path.exists(streamlit_dotenv):
                load_dotenv(streamlit_dotenv)
            else:
                logger.warning("No .env file found in script, fastapi, or streamlit directories")
        
        # Check required environment variables
        required_vars = [
            "AWS_DEFAULT_REGION",
            "AWS_BEARER_TOKEN_BEDROCK"
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.environ.get(var):
                missing_vars.append(var)
        
        if missing_vars:
            logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
            return False
        
        logger.info("✅ Environment variables loaded successfully")
        
        # Try to import Bedrock client
        try:
            from fastapi.bedrock_client import BedrockClient
        except ImportError as e:
            logger.error(f"Failed to import BedrockClient: {e}")
            return False
        
        logger.info("✅ Bedrock client imported successfully")
        
        # Initialize Bedrock client
        try:
            bedrock_client = BedrockClient()
        except Exception as e:
            logger.error(f"Failed to initialize Bedrock client: {e}")
            return False
        
        logger.info("✅ Bedrock client initialized successfully")
        
        # Test basic chat functionality
        logger.info("Testing Bedrock API with simple conversation...")
        
        try:
            response = bedrock_client.chat_completion(
                system_prompt="You are a helpful assistant. Respond with 'OK' if you're working properly.",
                messages=[{"role": "user", "content": "Are you working properly?"}],
                temperature=0.0,
                max_tokens=10,
                stream=False
            )
            
            logger.info(f"✅ Bedrock API call successful")
            logger.info(f"  Model used: {response['model']}")
            logger.info(f"  Response: {response['text']}")
            logger.info(f"  Token usage: {response['tokens_used']}")
            
            if "OK" in response["text"]:
                logger.info("✅ Bedrock API is responding correctly")
            else:
                logger.warning(f"⚠️ Unexpected response: {response['text']}")
            
        except Exception as e:
            logger.error(f"Failed to call Bedrock API: {e}")
            return False
        
        logger.info("\n✅ All Bedrock tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"Test failed with unexpected error: {e}", exc_info=True)
        return False

def test_mongodb_connection():
    """Test MongoDB connection"""
    try:
        logger.info("Testing MongoDB connection...")
        
        from fastapi.database import DatabaseManager
        
        try:
            db = DatabaseManager()
            
            # Test connection
            db.client.admin.command('ping')
            logger.info("✅ MongoDB connection established")
            
            # Test database operations
            collections = db.db.list_collection_names()
            logger.info(f"✅ Database collections: {collections}")
            
            # Test creating and deleting a test document
            test_collection = db.db.test_connection
            test_id = test_collection.insert_one({"test": "connection"}).inserted_id
            logger.info(f"✅ Test document created: {test_id}")
            
            test_collection.delete_one({"_id": test_id})
            logger.info(f"✅ Test document deleted")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            return False
            
    except ImportError as e:
        logger.error(f"Failed to import DatabaseManager: {e}")
        return False

def main():
    """Main test function"""
    logger.info("=" * 50)
    logger.info("Custom GPT Platform - Connection Test")
    logger.info("=" * 50)
    
    all_passed = True
    
    logger.info("\n1. Testing Bedrock API connection...")
    bedrock_passed = test_bedrock_connection()
    all_passed = all_passed and bedrock_passed
    
    logger.info("\n2. Testing MongoDB connection...")
    mongodb_passed = test_mongodb_connection()
    all_passed = all_passed and mongodb_passed
    
    logger.info("\n" + "=" * 50)
    logger.info("Test Results Summary")
    logger.info("=" * 50)
    
    logger.info(f"Bedrock API: {'✅ Passed' if bedrock_passed else '❌ Failed'}")
    logger.info(f"MongoDB: {'✅ Passed' if mongodb_passed else '❌ Failed'}")
    logger.info(f"Overall: {'✅ All tests passed' if all_passed else '❌ Some tests failed'}")
    
    return all_passed

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)