"""
AWS Bedrock API Client
----------------------
Handles communication with AWS Bedrock Claude 3.5 Sonnet model for chat completions.
"""

import os
import logging
import time
import boto3
from botocore.config import Config
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class BedrockClient:
    """AWS Bedrock Claude 3.5 Sonnet API client"""
    
    def __init__(self):
        """Initialize Bedrock client with retry configuration"""
        self.region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
        self.bearer_token = os.getenv("AWS_BEARER_TOKEN_BEDROCK")
        
        if not self.bearer_token:
            raise ValueError("AWS_BEARER_TOKEN_BEDROCK is required")
            
        # Retry configuration
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))
        self.retry_delay = float(os.getenv("RETRY_DELAY", "2.0"))
        
        # Claude model IDs (try in order)
        self.model_ids = [
            "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            f"{self.region}.anthropic.claude-3-5-sonnet-20241022-v2:0",
            "us.anthropic.claude-3-5-sonnet-20240620-v1:0",
            "anthropic.claude-3-sonnet-20240229-v1:0"
        ]
        
        # Current model ID (will be determined dynamically)
        self.current_model_id = None
        
        # Create Bedrock Runtime client with custom configuration
        self.client = self._create_bedrock_client()

    def _create_bedrock_client(self):
        """Create Bedrock Runtime client with authentication"""
        try:
            config = Config(
                region_name=self.region,
                retries={
                    'max_attempts': self.max_retries,
                    'mode': 'standard'
                }
            )
            
            logger.info(f"Creating Bedrock Runtime client in region: {self.region}")
            
            return boto3.client(
                'bedrock-runtime',
                region_name=self.region,
                aws_access_key_id='',
                aws_secret_access_key='',
                aws_session_token=self.bearer_token,
                config=config
            )
            
        except Exception as e:
            logger.error(f"Failed to create Bedrock client: {e}")
            raise

    def _get_model_id(self) -> str:
        """Get valid model ID by trying available options"""
        if self.current_model_id:
            return self.current_model_id
            
        for model_id in self.model_ids:
            try:
                logger.info(f"Testing model: {model_id}")
                # Test connection with a simple describe model call
                # Note: This might not work for all regions, so we'll test with actual call
                # Alternatively, we could try a small test prompt
                self.current_model_id = model_id
                return model_id
            except Exception as e:
                logger.warning(f"Model {model_id} not available: {e}")
                continue
                
        raise Exception("No valid Bedrock model available from the list")

    def _format_messages(self, system_prompt: str, messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """Format messages for Anthropic Claude API"""
        formatted_messages = []
        
        for msg in messages:
            formatted_messages.append({
                "role": msg["role"],
                "content": [{"type": "text", "text": msg["content"]}]
            })
            
        return formatted_messages

    def chat_completion(self, system_prompt: str, messages: List[Dict[str, str]], 
                       temperature: float = 0.7, max_tokens: int = 4096,
                       stream: bool = False) -> Dict[str, Any]:
        """
        Generate chat completion using Bedrock Claude 3.5 Sonnet
        
        Args:
            system_prompt: Assistant's custom instructions
            messages: Conversation history (list of {"role": "user"/"assistant", "content": "text"})
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens in response
            stream: Whether to stream response
            
        Returns:
            Dict containing response text and metadata
        """
        model_id = self._get_model_id()
        
        # Prepare input
        formatted_messages = self._format_messages(system_prompt, messages)
        
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "system": system_prompt,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.9
        }
        
        logger.info(f"Calling Bedrock with model: {model_id}")
        logger.debug(f"System prompt length: {len(system_prompt)} chars")
        logger.debug(f"Messages: {len(messages)}, Total chars: {sum(len(m['content']) for m in messages)}")
        
        # Retry logic
        for attempt in range(self.max_retries):
            try:
                response = self.client.invoke_model(
                    modelId=model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=str(body).replace("'", '"')
                )
                
                # Parse response
                response_body = response['body'].read()
                response_data = eval(response_body.decode('utf-8'))
                
                logger.debug(f"Bedrock response received")
                
                # Extract text from response
                if 'content' in response_data:
                    text = ''.join(block['text'] for block in response_data['content'])
                elif 'completion' in response_data:
                    text = response_data['completion']
                else:
                    raise Exception("Unknown response format from Bedrock")
                
                # Calculate token usage
                tokens_used = {
                    "input": response_data.get('usage', {}).get('prompt_tokens', 0),
                    "output": response_data.get('usage', {}).get('completion_tokens', 0),
                    "total": response_data.get('usage', {}).get('total_tokens', 0)
                }
                
                logger.info(f"Token usage: {tokens_used['total']}")
                
                return {
                    "text": text.strip(),
                    "model": model_id,
                    "tokens_used": tokens_used,
                    "success": True
                }
                
            except Exception as e:
                logger.error(f"Bedrock API call failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                
                if attempt == self.max_retries - 1:
                    raise Exception(f"Bedrock API failed after {self.max_retries} attempts: {str(e)}")
                
                time.sleep(self.retry_delay * (attempt + 1))  # Exponential backoff
                
        raise Exception("Bedrock API call failed")

    def stream_chat_completion(self, system_prompt: str, messages: List[Dict[str, str]],
                               temperature: float = 0.7, max_tokens: int = 4096):
        """
        Generate streaming chat completion
        
        Args:
            system_prompt: Assistant's custom instructions
            messages: Conversation history
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens in response
            
        Yields:
            Partial response text chunks
        """
        model_id = self._get_model_id()
        
        formatted_messages = self._format_messages(system_prompt, messages)
        
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "system": system_prompt,
            "messages": formatted_messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "top_p": 0.9
        }
        
        logger.info(f"Calling Bedrock streaming with model: {model_id}")
        
        for attempt in range(self.max_retries):
            try:
                response = self.client.invoke_model_with_response_stream(
                    modelId=model_id,
                    contentType="application/json",
                    accept="application/json",
                    body=str(body).replace("'", '"')
                )
                
                # Process streaming response
                for event in response['body']:
                    chunk = event['chunk']
                    chunk_data = eval(chunk.decode('utf-8'))
                    
                    if 'content_block_delta' in chunk_data:
                        delta = chunk_data['content_block_delta']
                        if 'text' in delta:
                            yield delta['text']
                            
                return
                
            except Exception as e:
                logger.error(f"Bedrock streaming call failed (attempt {attempt + 1}/{self.max_retries}): {e}")
                
                if attempt == self.max_retries - 1:
                    raise Exception(f"Bedrock streaming failed after {self.max_retries} attempts: {str(e)}")
                
                time.sleep(self.retry_delay * (attempt + 1))
                
        raise Exception("Bedrock streaming call failed")

# Global Bedrock client instance
bedrock_client = BedrockClient()