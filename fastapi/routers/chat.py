"""
Chat Management Router
----------------------
Handles API endpoints for chat functionality with assistants.
"""

import os
import logging
import time
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse, StreamingResponse
from datetime import datetime

from ..models import (
    ChatRequest,
    ChatResponse,
    MessageListResponse,
    BaseResponse,
    StreamingChunk
)
from ..database import db
from ..bedrock_client import bedrock_client

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize router
router = APIRouter(
    prefix="/api/assistants/{assistant_id}/chat",
    tags=["chat"],
    responses={
        404: {"description": "Assistant not found"},
        400: {"description": "Bad request"},
        500: {"description": "Internal server error"}
    }
)

# Configuration from environment variables
CONVERSATION_HISTORY_LIMIT = int(os.getenv("CONVERSATION_HISTORY_LIMIT", "10"))
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "5000"))

# ==================== API Endpoints ====================

@router.post("/", response_model=ChatResponse)
async def send_message(assistant_id: str, chat_request: ChatRequest):
    """
    Send a message to an assistant and get a response.
    Optionally streams the response.
    """
    try:
        logger.info(f"Received chat request for assistant: {assistant_id}")
        
        # Validate input
        if len(chat_request.message) > MAX_MESSAGE_LENGTH:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Message too long (maximum {MAX_MESSAGE_LENGTH} characters)"
            )
            
        # Get assistant details
        assistant = db.get_assistant(assistant_id, user_id="default_user")
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        # Get or create conversation
        conversations = db.get_conversations(assistant_id, user_id="default_user")
        if conversations:
            conversation = conversations[0]  # Use first conversation for simplicity
        else:
            conversation = db.create_conversation(
                assistant_id=assistant_id,
                user_id="default_user"
            )
            
        # Create user message
        user_message = db.create_message(
            conversation_id=conversation["id"],
            role="user",
            content=chat_request.message
        )
        
        # Get conversation history for context
        history = db.get_messages(
            conversation_id=conversation["id"],
            user_id="default_user",
            limit=CONVERSATION_HISTORY_LIMIT * 2  # Each turn has 2 messages
        )
        
        # Format messages for Bedrock API
        formatted_messages = []
        for msg in history:
            formatted_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
            
        logger.debug(f"Using {len(formatted_messages)} messages for context")
        
        # Call Bedrock API for response
        if chat_request.stream:
            # Streaming response
            async def event_generator():
                full_response = ""
                tokens_used = {"input": 0, "output": 0, "total": 0}
                
                try:
                    # Note: Streaming is not implemented in Bedrock client yet
                    # This is a placeholder
                    response = bedrock_client.chat_completion(
                        system_prompt=assistant["instructions"],
                        messages=formatted_messages,
                        temperature=chat_request.temperature,
                        max_tokens=chat_request.max_tokens,
                        stream=False
                    )
                    
                    full_response = response["text"]
                    tokens_used = response["tokens_used"]
                    
                    # Simulate streaming
                    chunk_size = 50
                    for i in range(0, len(full_response), chunk_size):
                        chunk = full_response[i:i+chunk_size]
                        yield f"data: {chunk}\n\n"
                        time.sleep(0.1)
                        
                    yield "data: [DONE]\n\n"
                    
                except Exception as e:
                    logger.error(f"Streaming chat failed: {e}")
                    yield f"data: [ERROR: {str(e)}]\n\n"
                    yield "data: [DONE]\n\n"
                
                finally:
                    # Create assistant message in database
                    db.create_message(
                        conversation_id=conversation["id"],
                        role="assistant",
                        content=full_response,
                        tokens_used=tokens_used["total"]
                    )
            
            return StreamingResponse(
                event_generator(),
                media_type="text/event-stream"
            )
            
        else:
            # Non-streaming response
            response = bedrock_client.chat_completion(
                system_prompt=assistant["instructions"],
                messages=formatted_messages,
                temperature=chat_request.temperature,
                max_tokens=chat_request.max_tokens,
                stream=False
            )
            
            # Create assistant message in database
            assistant_message = db.create_message(
                conversation_id=conversation["id"],
                role="assistant",
                content=response["text"],
                tokens_used=response["tokens_used"]["total"]
            )
            
            logger.info(f"Chat response sent to assistant: {assistant_id}")
            
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "success": True,
                    "message": "Message processed successfully",
                    "data": {
                        "message": assistant_message,
                        "tokens_used": response["tokens_used"]
                    }
                }
            )
            
    except HTTPException as e:
        logger.error(f"Chat request failed: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Chat request failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process chat request: {str(e)}"
        )

@router.get("/conversations", response_model=MessageListResponse)
async def get_conversation_history(
    assistant_id: str,
    limit: int = Query(100, description="Maximum number of messages to return"),
    offset: int = Query(0, description="Offset for pagination")
):
    """Get conversation history with an assistant"""
    try:
        logger.info(f"Fetching conversation history for assistant: {assistant_id}")
        
        # Validate assistant exists
        assistant = db.get_assistant(assistant_id, user_id="default_user")
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        # Get conversations for the assistant
        conversations = db.get_conversations(assistant_id, user_id="default_user")
        
        if not conversations:
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "success": True,
                    "data": []
                }
            )
            
        # Get all messages from the first conversation (for simplicity)
        conversation = conversations[0]
        messages = db.get_messages(
            conversation_id=conversation["id"],
            user_id="default_user"
        )
        
        # Apply pagination
        if offset > 0 and offset < len(messages):
            messages = messages[offset:]
        if limit > 0:
            messages = messages[:limit]
            
        logger.info(f"Found {len(messages)} messages for assistant: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "data": messages
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error fetching conversation history: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error fetching conversation history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversation history"
        )

@router.delete("/conversations", response_model=BaseResponse)
async def clear_conversation_history(assistant_id: str):
    """Clear all conversation history with an assistant"""
    try:
        logger.info(f"Clearing conversation history for assistant: {assistant_id}")
        
        # Validate assistant exists
        assistant = db.get_assistant(assistant_id, user_id="default_user")
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        # Get conversations for the assistant
        conversations = db.get_conversations(assistant_id, user_id="default_user")
        
        for conversation in conversations:
            success = db.clear_messages(
                conversation_id=conversation["id"],
                user_id="default_user"
            )
            
            if success:
                logger.info(f"Cleared messages from conversation: {conversation['id']}")
                
        logger.info(f"Conversation history cleared for assistant: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Conversation history cleared successfully"
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error clearing conversation history: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error clearing conversation history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to clear conversation history"
        )

@router.post("/conversations/new", response_model=BaseResponse)
async def start_new_conversation(assistant_id: str):
    """Start a new conversation with an assistant"""
    try:
        logger.info(f"Starting new conversation with assistant: {assistant_id}")
        
        # Validate assistant exists
        assistant = db.get_assistant(assistant_id, user_id="default_user")
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        # Create new conversation
        conversation = db.create_conversation(
            assistant_id=assistant_id,
            user_id="default_user"
        )
        
        logger.info(f"New conversation started: {conversation['id']}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "New conversation started successfully"
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error starting new conversation: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error starting new conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start new conversation"
        )

@router.get("/export", response_model=ChatResponse)
async def export_conversation_history(assistant_id: str, format: str = Query("json", description="Export format: json or text")):
    """Export conversation history in JSON or text format"""
    try:
        logger.info(f"Exporting conversation history for assistant: {assistant_id}")
        
        # Validate assistant exists
        assistant = db.get_assistant(assistant_id, user_id="default_user")
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        # Get conversations
        conversations = db.get_conversations(assistant_id, user_id="default_user")
        
        if not conversations:
            return JSONResponse(
                status_code=status.HTTP_200_OK,
                content={
                    "success": True,
                    "data": {"content": "", "format": format}
                }
            )
            
        # Get messages
        conversation = conversations[0]
        messages = db.get_messages(
            conversation_id=conversation["id"],
            user_id="default_user"
        )
        
        if format == "json":
            export_data = {
                "assistant": {
                    "name": assistant["name"],
                    "description": assistant["description"],
                    "instructions": assistant["instructions"]
                },
                "conversation_id": conversation["id"],
                "created_at": conversation["created_at"],
                "messages": messages
            }
            
        elif format == "text":
            lines = []
            lines.append(f"Conversation with: {assistant['name']}")
            lines.append(f"Description: {assistant['description']}")
            lines.append(f"Created: {conversation['created_at']}")
            lines.append("=" * 50)
            lines.append("")
            
            for msg in messages:
                role = "User" if msg["role"] == "user" else "Assistant"
                timestamp = msg["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
                lines.append(f"{role} [{timestamp}]:")
                lines.append(msg["content"])
                lines.append("")
                lines.append("-" * 30)
                lines.append("")
                
            export_data = {
                "content": "\n".join(lines),
                "format": format
            }
            
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid format. Supported formats: json, text"
            )
            
        logger.info(f"Exported {len(messages)} messages in {format} format")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "data": export_data
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error exporting conversation: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error exporting conversation: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to export conversation"
        )