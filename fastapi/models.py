"""
Pydantic Models for API Request/Response Validation
---------------------------------------------------
Defines data models for request validation and response serialization.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from datetime import datetime
from enum import Enum

# ==================== Shared Models ====================

class RoleEnum(str, Enum):
    """Message role types"""
    user = "user"
    assistant = "assistant"

class BaseResponse(BaseModel):
    """Base response model with success status and message"""
    success: bool = Field(default=True)
    message: str = Field(default="Operation completed successfully")
    
    class Config:
        from_attributes = True

# ==================== Assistant Models ====================

class AssistantCreate(BaseModel):
    """Model for creating a new assistant"""
    name: str = Field(..., min_length=1, max_length=200, description="Assistant name")
    description: str = Field(..., min_length=1, max_length=500, description="Assistant description")
    instructions: str = Field(..., min_length=10, max_length=10000, description="System prompt/instructions")
    is_shared: bool = Field(default=False, description="Whether the assistant is publicly shared")
    
    @validator("name")
    def name_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()
        
    @validator("description")
    def description_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip()
        
    @validator("instructions")
    def instructions_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Instructions cannot be empty")
        return v.strip()

class AssistantUpdate(BaseModel):
    """Model for updating an existing assistant"""
    name: Optional[str] = Field(None, min_length=1, max_length=200, description="Assistant name")
    description: Optional[str] = Field(None, min_length=1, max_length=500, description="Assistant description")
    instructions: Optional[str] = Field(None, min_length=10, max_length=10000, description="System prompt/instructions")
    is_shared: Optional[bool] = Field(None, description="Whether the assistant is publicly shared")
    
    @validator("name")
    def name_must_not_be_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip() if v is not None else None
        
    @validator("description")
    def description_must_not_be_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError("Description cannot be empty")
        return v.strip() if v is not None else None
        
    @validator("instructions")
    def instructions_must_not_be_empty(cls, v):
        if v is not None and not v.strip():
            raise ValueError("Instructions cannot be empty")
        return v.strip() if v is not None else None

class Assistant(BaseModel):
    """Model representing an assistant"""
    id: str = Field(..., description="Assistant unique identifier")
    user_id: str = Field(..., description="User ID who owns the assistant")
    name: str = Field(..., description="Assistant name")
    description: str = Field(..., description="Assistant description")
    instructions: str = Field(..., description="System prompt/instructions")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    is_shared: bool = Field(default=False, description="Whether the assistant is publicly shared")
    share_url: Optional[str] = Field(None, description="Share URL for the assistant")
    
    class Config:
        from_attributes = True

class AssistantListResponse(BaseResponse):
    """Response model for list of assistants"""
    data: List[Assistant] = Field(default_factory=list)

class AssistantResponse(BaseResponse):
    """Response model for single assistant"""
    data: Optional[Assistant] = Field(None)

# ==================== Conversation Models ====================

class Conversation(BaseModel):
    """Model representing a conversation"""
    id: str = Field(..., description="Conversation unique identifier")
    assistant_id: str = Field(..., description="Assistant ID associated with the conversation")
    user_id: str = Field(..., description="User ID who owns the conversation")
    created_at: datetime = Field(..., description="Creation timestamp")
    updated_at: datetime = Field(..., description="Last update timestamp")
    
    class Config:
        from_attributes = True

class ConversationListResponse(BaseResponse):
    """Response model for list of conversations"""
    data: List[Conversation] = Field(default_factory=list)

class ConversationResponse(BaseResponse):
    """Response model for single conversation"""
    data: Optional[Conversation] = Field(None)

# ==================== Message Models ====================

class MessageCreate(BaseModel):
    """Model for creating a new message"""
    content: str = Field(..., min_length=1, max_length=5000, description="Message content")
    
    @validator("content")
    def content_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Message content cannot be empty")
        return v.strip()

class Message(BaseModel):
    """Model representing a message"""
    id: str = Field(..., description="Message unique identifier")
    conversation_id: str = Field(..., description="Conversation ID")
    role: RoleEnum = Field(..., description="Message role (user or assistant)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(..., description="Message timestamp")
    tokens_used: Optional[int] = Field(None, description="Tokens used for this message")
    
    class Config:
        from_attributes = True

class MessageListResponse(BaseResponse):
    """Response model for list of messages"""
    data: List[Message] = Field(default_factory=list)

class MessageResponse(BaseResponse):
    """Response model for single message"""
    data: Optional[Message] = Field(None)

# ==================== Chat Models ====================

class ChatRequest(BaseModel):
    """Model for chat completion request"""
    message: str = Field(..., min_length=1, max_length=5000, description="User's message")
    temperature: float = Field(default=0.7, ge=0.0, le=1.0, description="Temperature for generation")
    max_tokens: int = Field(default=4096, ge=1, le=8192, description="Max tokens in response")
    stream: bool = Field(default=False, description="Whether to stream the response")
    
    @validator("message")
    def message_must_not_be_empty(cls, v):
        if not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()

class ChatResponse(BaseResponse):
    """Response model for chat completion"""
    data: Optional[Dict[str, Any]] = Field(None)

class ChatMessage(BaseModel):
    """Model for chat messages with conversation context"""
    role: RoleEnum = Field(..., description="Message role")
    content: str = Field(..., description="Message content")
    
    class Config:
        from_attributes = True

class StreamingChunk(BaseModel):
    """Model for streaming response chunks"""
    chunk: str = Field(..., description="Response chunk")
    done: bool = Field(default=False, description="Whether streaming is complete")

# ==================== Template Models ====================

class AssistantTemplate(BaseModel):
    """Model representing an assistant template"""
    name: str = Field(..., description="Template name")
    description: str = Field(..., description="Template description")
    instructions: str = Field(..., description="Template instructions")

# ==================== Analytics Models ====================

class TokenUsage(BaseModel):
    """Model for token usage statistics"""
    input: int = Field(default=0, description="Input tokens used")
    output: int = Field(default=0, description="Output tokens used")
    total: int = Field(default=0, description="Total tokens used")

class ConversationStats(BaseModel):
    """Model for conversation statistics"""
    conversation_id: str = Field(..., description="Conversation ID")
    message_count: int = Field(default=0, description="Number of messages")
    tokens_used: TokenUsage = Field(default_factory=TokenUsage, description="Total tokens used")
    created_at: datetime = Field(..., description="Creation timestamp")
    last_message_at: datetime = Field(..., description="Last message timestamp")

class AnalyticsResponse(BaseResponse):
    """Response model for analytics data"""
    data: Optional[Dict[str, Any]] = Field(None)