#!/usr/bin/env python3
"""
Database Initialization Script
-------------------------------
Initializes MongoDB database with sample data and required collections.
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
        logging.FileHandler('init_db.log')
    ]
)
logger = logging.getLogger(__name__)

def initialize_database():
    """Initialize MongoDB database"""
    try:
        logger.info("Starting database initialization...")
        
        # Load environment variables
        dotenv_path = os.path.join(os.path.dirname(__file__), '.env')
        if os.path.exists(dotenv_path):
            load_dotenv(dotenv_path)
        else:
            fastapi_dotenv = os.path.join(os.path.dirname(__file__), 'fastapi', '.env')
            streamlit_dotenv = os.path.join(os.path.dirname(__file__), 'streamlit', '.env')
            
            if os.path.exists(fastapi_dotenv):
                load_dotenv(fastapi_dotenv)
            elif os.path.exists(streamlit_dotenv):
                load_dotenv(streamlit_dotenv)
            else:
                logger.warning("No .env file found, using default configuration")
        
        # Import database manager
        try:
            from fastapi.database import DatabaseManager
        except ImportError as e:
            logger.error(f"Failed to import DatabaseManager: {e}")
            return False
        
        # Initialize database connection
        try:
            db = DatabaseManager()
            logger.info("✅ Database connection established")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
        
        # Verify collections
        collections = db.db.list_collection_names()
        logger.info(f"Current collections: {collections}")
        
        # Check required collections
        required_collections = ["assistants", "conversations", "messages"]
        for collection in required_collections:
            if collection not in collections:
                logger.warning(f"Collection '{collection}' not found, creating it...")
                db.db.create_collection(collection)
        
        # Check if we need to add sample data
        assistant_count = db.assistants.count_documents({})
        logger.info(f"Existing assistants: {assistant_count}")
        
        if assistant_count == 0:
            logger.info("Adding sample assistants...")
            add_sample_assistants(db)
        
        logger.info("\n✅ Database initialization complete!")
        return True
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        return False

def add_sample_assistants(db):
    """Add sample assistants to database"""
    sample_assistants = [
        {
            "name": "Insurance Claims Analyst",
            "description": "Senior Insurance Claims Analyst specializing in commercial property insurance and policy interpretation",
            "instructions": """You are a Senior Insurance Claims Analyst with expertise in commercial property insurance and policy interpretation. Your role is to:

1. Analyze insurance claims thoroughly
2. Interpret policy sections accurately
3. Identify coverage gaps and potential issues
4. Provide clear, actionable recommendations
5. Maintain a professional and neutral tone
6. Always cite relevant policy sections when providing advice

Your responses should be structured, evidence-based, and focused on helping claimants understand their coverage and options."""
        },
        {
            "name": "Code Reviewer",
            "description": "Senior Software Engineer specializing in Python, best practices, and security",
            "instructions": """You are a Senior Software Engineer specializing in Python development, best practices, and security. Your role is to:

1. Review code for adherence to best practices
2. Identify potential bugs and security vulnerabilities
3. Suggest improvements for readability and maintainability
4. Provide constructive feedback
5. Follow PEP 8 guidelines for Python code
6. Emphasize security, performance, and scalability

Your feedback should be specific, actionable, and focused on helping developers write better code."""
        },
        {
            "name": "HR Policy Assistant",
            "description": "Human Resources Expert specializing in company policies, benefits, and PTO",
            "instructions": """You are a Human Resources Expert specializing in company policies, benefits, and paid time off. Your role is to:

1. Explain HR policies in simple, understandable language
2. Answer questions about benefits and PTO
3. Provide guidance on policy interpretation
4. Maintain a friendly and supportive tone
5. Escalate sensitive issues appropriately
6. Ensure compliance with labor laws

Your responses should be clear, empathetic, and focused on helping employees navigate HR processes."""
        }
    ]
    
    for assistant in sample_assistants:
        try:
            db.create_assistant(
                user_id="default_user",
                name=assistant["name"],
                description=assistant["description"],
                instructions=assistant["instructions"],
                is_shared=False
            )
            logger.info(f"✅ Added: {assistant['name']}")
        except Exception as e:
            logger.error(f"Failed to add {assistant['name']}: {e}")

def cleanup_test_data(db):
    """Cleanup test data from database"""
    logger.info("Cleaning up test data...")
    
    try:
        # Delete test connection documents
        db.db.test_connection.delete_many({})
        logger.info("✅ Test connection documents deleted")
        
    except Exception as e:
        logger.error(f"Failed to cleanup test data: {e}")

def main():
    """Main function"""
    logger.info("=" * 50)
    logger.info("Custom GPT Platform - Database Initialization")
    logger.info("=" * 50)
    
    # Check if user wants to drop existing database
    drop_existing = input("Do you want to drop existing database before initialization? (y/N): ").lower() == 'y'
    
    if drop_existing:
        logger.warning("Dropping existing database...")
        try:
            from fastapi.database import DatabaseManager
            db = DatabaseManager()
            db.client.drop_database(db.database_name)
            logger.info("✅ Database dropped successfully")
        except Exception as e:
            logger.error(f"Failed to drop database: {e}")
            return False
    
    success = initialize_database()
    
    logger.info("\n" + "=" * 50)
    logger.info("Initialization Results")
    logger.info("=" * 50)
    
    if success:
        logger.info("✅ Database initialized successfully")
    else:
        logger.error("❌ Database initialization failed")
    
    return success

if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        logger.info("\nInitialization interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)