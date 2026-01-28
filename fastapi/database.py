"""
MongoDB Database Connection and Operations
-----------------------------------------
Handles database interactions for storing and retrieving assistants, conversations, and messages.
"""

import os
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from pymongo import MongoClient
from pymongo.collection import Collection
from bson import ObjectId
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class DatabaseManager:
    """MongoDB database manager for the custom GPT platform"""
    
    def __init__(self):
        """Initialize database connection"""
        self.mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
        self.database_name = os.getenv("MONGODB_DATABASE", "custom_gpt_platform")
        self.client: Optional[MongoClient] = None
        self.db = None
        
        # Collections
        self.assistants: Optional[Collection] = None
        self.conversations: Optional[Collection] = None
        self.messages: Optional[Collection] = None
        
        self.connect()

    def connect(self):
        """Establish database connection"""
        try:
            logger.info(f"Connecting to MongoDB at {self.mongodb_uri}")
            self.client = MongoClient(self.mongodb_uri)
            
            # Test connection
            self.client.admin.command('ping')
            logger.info("Successfully connected to MongoDB")
            
            # Get database and collections
            self.db = self.client[self.database_name]
            self.assistants = self.db.assistants
            self.conversations = self.db.conversations
            self.messages = self.db.messages
            
            # Create indexes for better performance
            self._create_indexes()
            
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def _create_indexes(self):
        """Create necessary database indexes"""
        try:
            # Indexes for assistants
            self.assistants.create_index("user_id")
            self.assistants.create_index("is_shared")
            
            # Ensure share_url index is sparse unique (drop existing index first if needed)
            try:
                self.assistants.drop_index("share_url_1")
                logger.info("Dropped existing share_url index")
            except Exception:
                pass
                
            # Create sparse unique index that ignores null values
            self.assistants.create_index("share_url", unique=True, sparse=True)
            
            # Indexes for conversations
            self.conversations.create_index("assistant_id")
            self.conversations.create_index("user_id")
            
            # Indexes for messages
            self.messages.create_index("conversation_id")
            self.messages.create_index([("conversation_id", 1), ("timestamp", 1)])
            
            logger.info("Database indexes created successfully")
            
        except Exception as e:
            logger.warning(f"Failed to create indexes: {e}")

    # ==================== Assistant Operations ====================

    def create_assistant(self, user_id: str, name: str, description: str, 
                       instructions: str, is_shared: bool = False, 
                       share_url: Optional[str] = None) -> Dict[str, Any]:
        """Create a new assistant"""
        try:
            assistant_data = {
                "user_id": user_id,
                "name": name.strip(),
                "description": description.strip(),
                "instructions": instructions.strip(),
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow(),
                "is_shared": is_shared,
                "share_url": share_url
            }
            
            result = self.assistants.insert_one(assistant_data)
            
            assistant = self.assistants.find_one({"_id": result.inserted_id})
            logger.info(f"Created assistant: {result.inserted_id}")
            
            return self._serialize_document(assistant)
            
        except Exception as e:
            logger.error(f"Failed to create assistant: {e}")
            raise

    def get_assistants(self, user_id: str, include_shared: bool = True) -> List[Dict[str, Any]]:
        """Get all assistants for a user"""
        try:
            query = {"user_id": user_id}
            if include_shared:
                query = {"$or": [{"user_id": user_id}, {"is_shared": True}]}
                
            assistants = list(self.assistants.find(query).sort("created_at", -1))
            return [self._serialize_document(assistant) for assistant in assistants]
            
        except Exception as e:
            logger.error(f"Failed to get assistants: {e}")
            raise

    def get_assistant(self, assistant_id: str, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get a specific assistant by ID"""
        try:
            query = {"_id": ObjectId(assistant_id)}
            
            if user_id:
                query = {"$or": [
                    {"_id": ObjectId(assistant_id), "user_id": user_id},
                    {"_id": ObjectId(assistant_id), "is_shared": True}
                ]}
                
            assistant = self.assistants.find_one(query)
            return self._serialize_document(assistant) if assistant else None
            
        except Exception as e:
            logger.error(f"Failed to get assistant: {e}")
            raise

    def update_assistant(self, assistant_id: str, user_id: str, 
                       updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Update an existing assistant"""
        try:
            updates["updated_at"] = datetime.utcnow()
            
            result = self.assistants.update_one(
                {"_id": ObjectId(assistant_id), "user_id": user_id},
                {"$set": updates}
            )
            
            if result.modified_count > 0:
                assistant = self.assistants.find_one({"_id": ObjectId(assistant_id)})
                logger.info(f"Updated assistant: {assistant_id}")
                return self._serialize_document(assistant)
                
            return None
            
        except Exception as e:
            logger.error(f"Failed to update assistant: {e}")
            raise

    def delete_assistant(self, assistant_id: str, user_id: str) -> bool:
        """Delete an assistant and all associated conversations/messages"""
        try:
            # Get all conversations for the assistant
            conversations = list(self.conversations.find(
                {"assistant_id": ObjectId(assistant_id), "user_id": user_id}
            ))
            
            # Delete all messages for these conversations
            conversation_ids = [conv["_id"] for conv in conversations]
            if conversation_ids:
                self.messages.delete_many({"conversation_id": {"$in": conversation_ids}})
            
            # Delete conversations
            self.conversations.delete_many({"assistant_id": ObjectId(assistant_id), "user_id": user_id})
            
            # Delete the assistant
            result = self.assistants.delete_one(
                {"_id": ObjectId(assistant_id), "user_id": user_id}
            )
            
            if result.deleted_count > 0:
                logger.info(f"Deleted assistant: {assistant_id}")
                
            return result.deleted_count > 0
            
        except Exception as e:
            logger.error(f"Failed to delete assistant: {e}")
            raise

    # ==================== Conversation Operations ====================

    def create_conversation(self, assistant_id: str, user_id: str) -> Dict[str, Any]:
        """Create a new conversation"""
        try:
            conversation_data = {
                "assistant_id": ObjectId(assistant_id),
                "user_id": user_id,
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
            
            result = self.conversations.insert_one(conversation_data)
            
            conversation = self.conversations.find_one({"_id": result.inserted_id})
            logger.info(f"Created conversation: {result.inserted_id}")
            
            return self._serialize_document(conversation)
            
        except Exception as e:
            logger.error(f"Failed to create conversation: {e}")
            raise

    def get_conversations(self, assistant_id: str, user_id: str) -> List[Dict[str, Any]]:
        """Get all conversations for an assistant"""
        try:
            conversations = list(self.conversations.find(
                {"assistant_id": ObjectId(assistant_id), "user_id": user_id}
            ).sort("created_at", -1))
            
            return [self._serialize_document(conv) for conv in conversations]
            
        except Exception as e:
            logger.error(f"Failed to get conversations: {e}")
            raise

    def get_conversation(self, conversation_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific conversation by ID"""
        try:
            conversation = self.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            return self._serialize_document(conversation) if conversation else None
            
        except Exception as e:
            logger.error(f"Failed to get conversation: {e}")
            raise

    def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Delete a conversation and all associated messages"""
        try:
            # Delete messages
            self.messages.delete_many({"conversation_id": ObjectId(conversation_id)})
            
            # Delete conversation
            result = self.conversations.delete_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            if result.deleted_count > 0:
                logger.info(f"Deleted conversation: {conversation_id}")
                
            return result.deleted_count > 0
            
        except Exception as e:
            logger.error(f"Failed to delete conversation: {e}")
            raise

    # ==================== Message Operations ====================

    def create_message(self, conversation_id: str, role: str, content: str, 
                     tokens_used: Optional[int] = None) -> Dict[str, Any]:
        """Create a new message"""
        try:
            message_data = {
                "conversation_id": ObjectId(conversation_id),
                "role": role,
                "content": content.strip(),
                "timestamp": datetime.utcnow(),
                "tokens_used": tokens_used
            }
            
            result = self.messages.insert_one(message_data)
            
            message = self.messages.find_one({"_id": result.inserted_id})
            logger.info(f"Created message: {result.inserted_id}")
            
            return self._serialize_document(message)
            
        except Exception as e:
            logger.error(f"Failed to create message: {e}")
            raise

    def get_messages(self, conversation_id: str, user_id: str, 
                    limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Get messages for a conversation"""
        try:
            # Verify conversation belongs to user
            conversation = self.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            if not conversation:
                return []
                
            query = {"conversation_id": ObjectId(conversation_id)}
            cursor = self.messages.find(query).sort("timestamp", 1)
            
            if limit:
                cursor = cursor.limit(limit)
                
            messages = list(cursor)
            return [self._serialize_document(msg) for msg in messages]
            
        except Exception as e:
            logger.error(f"Failed to get messages: {e}")
            raise

    def clear_messages(self, conversation_id: str, user_id: str) -> bool:
        """Clear all messages from a conversation"""
        try:
            result = self.messages.delete_many({
                "conversation_id": ObjectId(conversation_id),
                "user_id": user_id  # This would never match - need to fix
            })
            
            # Fix: Verify conversation belongs to user first
            conversation = self.conversations.find_one({
                "_id": ObjectId(conversation_id),
                "user_id": user_id
            })
            
            if conversation:
                result = self.messages.delete_many({"conversation_id": ObjectId(conversation_id)})
                logger.info(f"Cleared {result.deleted_count} messages from conversation: {conversation_id}")
                
            return conversation is not None
            
        except Exception as e:
            logger.error(f"Failed to clear messages: {e}")
            raise

    def _serialize_document(self, document: Dict[str, Any]) -> Dict[str, Any]:
        """Convert BSON document to JSON serializable format"""
        if document is None:
            return None
            
        serialized = document.copy()
        if "_id" in serialized:
            serialized["id"] = str(serialized.pop("_id"))
            
        # Convert ObjectId fields
        for key, value in serialized.items():
            if isinstance(value, ObjectId):
                serialized[key] = str(value)
                
        return serialized

    def close(self):
        """Close database connection"""
        if self.client:
            self.client.close()
            logger.info("Database connection closed")

# Global database instance
db = DatabaseManager()