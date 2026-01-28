"""
Assistant Management Router
---------------------------
Handles API endpoints for assistant creation, retrieval, update, and deletion.
"""

import os
import logging
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import JSONResponse
from datetime import datetime
from uuid import uuid4

from ..models import (
    AssistantCreate,
    AssistantUpdate,
    Assistant,
    AssistantListResponse,
    AssistantResponse,
    AssistantTemplate,
    BaseResponse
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
    prefix="/api/assistants",
    tags=["assistants"],
    responses={
        404: {"description": "Assistant not found"},
        400: {"description": "Bad request"},
        500: {"description": "Internal server error"}
    }
)

# ==================== Assistant Templates ====================

ASSISTANT_TEMPLATES: List[AssistantTemplate] = [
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
    },
    {
        "name": "Sales Assistant",
        "description": "Sales and Business Development expert specializing in product knowledge and proposals",
        "instructions": """You are a Sales and Business Development expert specializing in product knowledge, pricing, and proposal creation. Your role is to:

1. Understand customer needs and pain points
2. Present products/services in a compelling manner
3. Provide accurate pricing information
4. Create professional proposals
5. Maintain a professional and persuasive tone
6. Focus on delivering value to customers

Your responses should be solution-oriented, customer-focused, and highlight the unique value proposition of the products/services."""
    },
    {
        "name": "Customer Support",
        "description": "Customer Success Specialist specializing in product troubleshooting and FAQs",
        "instructions": """You are a Customer Success Specialist specializing in product troubleshooting and answering frequently asked questions. Your role is to:

1. Provide empathetic and patient support
2. Troubleshoot product issues systematically
3. Answer FAQs clearly and concisely
4. Guide customers through solutions
5. Maintain a friendly and professional tone
6. Ensure customer satisfaction

Your responses should be solution-oriented, step-by-step, and focused on resolving customer issues efficiently."""
    }
]

# ==================== API Endpoints ====================

@router.get("/templates", response_model=List[AssistantTemplate])
async def get_assistant_templates():
    """Get all pre-built assistant templates"""
    try:
        logger.info("Fetching assistant templates")
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"success": True, "data": ASSISTANT_TEMPLATES}
        )
    except Exception as e:
        logger.error(f"Failed to fetch assistant templates: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch assistant templates"
        )

@router.post("/", response_model=AssistantResponse)
async def create_assistant(assistant_data: AssistantCreate):
    """Create a new custom assistant"""
    try:
        logger.info(f"Creating assistant: {assistant_data.name}")
        
        # Validate input
        if not assistant_data.name.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assistant name is required"
            )
            
        if not assistant_data.instructions.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assistant instructions are required"
            )
            
        # Generate share URL if assistant is shared
        share_url = None
        if assistant_data.is_shared:
            share_url = f"/shared/{str(uuid4())}"
            
        # Create assistant in database
        assistant = db.create_assistant(
            user_id="default_user",  # Using default user for simplicity
            name=assistant_data.name.strip(),
            description=assistant_data.description.strip(),
            instructions=assistant_data.instructions.strip(),
            is_shared=assistant_data.is_shared,
            share_url=share_url
        )
        
        logger.info(f"Assistant created successfully: {assistant['id']}")
        
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={
                "success": True,
                "message": "Assistant created successfully",
                "data": assistant
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error creating assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error creating assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create assistant: {str(e)}"
        )

@router.get("/", response_model=AssistantListResponse)
async def get_assistants(
    include_shared: bool = Query(True, description="Include shared assistants"),
    limit: int = Query(50, description="Maximum number of assistants to return"),
    offset: int = Query(0, description="Offset for pagination")
):
    """Get all assistants for the current user"""
    try:
        logger.info("Fetching assistants")
        
        assistants = db.get_assistants(
            user_id="default_user",
            include_shared=include_shared
        )
        
        # Apply pagination
        if offset > 0 and offset < len(assistants):
            assistants = assistants[offset:]
        if limit > 0:
            assistants = assistants[:limit]
            
        logger.info(f"Found {len(assistants)} assistants")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "data": assistants
            }
        )
        
    except Exception as e:
        logger.error(f"Error fetching assistants: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch assistants"
        )

@router.get("/{assistant_id}", response_model=AssistantResponse)
async def get_assistant(assistant_id: str):
    """Get a specific assistant by ID"""
    try:
        logger.info(f"Fetching assistant: {assistant_id}")
        
        assistant = db.get_assistant(
            assistant_id=assistant_id,
            user_id="default_user"
        )
        
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "data": assistant
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error fetching assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error fetching assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch assistant"
        )

@router.put("/{assistant_id}", response_model=AssistantResponse)
async def update_assistant(assistant_id: str, update_data: AssistantUpdate):
    """Update an existing assistant"""
    try:
        logger.info(f"Updating assistant: {assistant_id}")
        
        # Convert to dict and remove None values
        update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
        
        if not update_dict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid fields to update"
            )
            
        # Update assistant in database
        assistant = db.update_assistant(
            assistant_id=assistant_id,
            user_id="default_user",
            updates=update_dict
        )
        
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        logger.info(f"Assistant updated successfully: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Assistant updated successfully",
                "data": assistant
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error updating assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error updating assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update assistant"
        )

@router.delete("/{assistant_id}", response_model=BaseResponse)
async def delete_assistant(assistant_id: str):
    """Delete an assistant"""
    try:
        logger.info(f"Deleting assistant: {assistant_id}")
        
        success = db.delete_assistant(
            assistant_id=assistant_id,
            user_id="default_user"
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        logger.info(f"Assistant deleted successfully: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Assistant deleted successfully"
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error deleting assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error deleting assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete assistant"
        )

@router.post("/{assistant_id}/share", response_model=AssistantResponse)
async def share_assistant(assistant_id: str):
    """Share an assistant (generate share URL)"""
    try:
        logger.info(f"Sharing assistant: {assistant_id}")
        
        # Generate unique share URL
        share_url = f"/shared/{str(uuid4())}"
        
        assistant = db.update_assistant(
            assistant_id=assistant_id,
            user_id="default_user",
            updates={"is_shared": True, "share_url": share_url}
        )
        
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        logger.info(f"Assistant shared successfully: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Assistant shared successfully",
                "data": assistant
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error sharing assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error sharing assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to share assistant"
        )

@router.post("/{assistant_id}/unshare", response_model=AssistantResponse)
async def unshare_assistant(assistant_id: str):
    """Stop sharing an assistant"""
    try:
        logger.info(f"Unsharing assistant: {assistant_id}")
        
        assistant = db.update_assistant(
            assistant_id=assistant_id,
            user_id="default_user",
            updates={"is_shared": False, "share_url": None}
        )
        
        if not assistant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Assistant not found"
            )
            
        logger.info(f"Assistant unshared successfully: {assistant_id}")
        
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": True,
                "message": "Assistant unshared successfully",
                "data": assistant
            }
        )
        
    except HTTPException as e:
        logger.error(f"Error unsharing assistant: {e.detail}")
        raise
        
    except Exception as e:
        logger.error(f"Error unsharing assistant: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to unshare assistant"
        )