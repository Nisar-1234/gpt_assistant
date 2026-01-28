"""
Chat Component for Streamlit App
--------------------------------
Provides UI for chat interface with assistants.
"""

import streamlit as st
import time
from typing import List, Dict, Any
from datetime import datetime

def show_chat_interface(
    db, 
    bedrock_client, 
    selected_assistant
):
    """Display chat interface for selected assistant"""
    if not selected_assistant:
        st.warning("⚠️ Select an assistant from the sidebar to start chatting")
        return
    
    # Chat header
    st.header(f"Chat with: {selected_assistant['name']}")
    st.caption(selected_assistant['description'])
    
    # Chat controls
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 Clear Chat History"):
            if st.confirm("Are you sure you want to clear the chat history?"):
                clear_chat_history(db, selected_assistant)
                st.success("Chat history cleared")
                st.rerun()
    
    with col2:
        if st.button("📄 Export as Text"):
            export_chat_history(db, selected_assistant, "text")
    
    with col3:
        if st.button("📄 Export as JSON"):
            export_chat_history(db, selected_assistant, "json")
    
    st.markdown("---")
    
    # Chat messages container
    chat_container = st.container()
    
    # Input area
    with st.form("chat_form", clear_on_submit=True):
        message_input = st.text_area(
            "Your message:",
            placeholder="Type your message here...",
            height=100,
            key="message_input"
        )
        
        col1, col2 = st.columns(2)
        
        with col1:
            temperature = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.0,
                value=0.7,
                step=0.1,
                help="Controls randomness: lower = more deterministic, higher = more creative"
            )
        
        with col2:
            max_tokens = st.slider(
                "Max Tokens",
                min_value=512,
                max_value=8192,
                value=4096,
                step=512,
                help="Maximum tokens in response"
            )
        
        send_button = st.form_submit_button("Send", type="primary", use_container_width=True)
    
    # Handle message submission
    if send_button and message_input.strip():
        send_message(
            db,
            bedrock_client,
            selected_assistant,
            message_input.strip(),
            temperature,
            max_tokens
        )
        st.rerun()
    
    # Display chat history
    display_chat_history(db, chat_container, selected_assistant)

def display_chat_history(db, container, selected_assistant):
    """Display chat history"""
    try:
        conversations = db.get_conversations(
            assistant_id=selected_assistant["id"],
            user_id="default_user"
        )
        
        if conversations:
            conversation = conversations[0]
            messages = db.get_messages(
                conversation_id=conversation["id"],
                user_id="default_user"
            )
            
            with container:
                for message in messages:
                    display_message(message)
        
    except Exception as e:
        st.error(f"Error loading chat history: {str(e)}")

def display_message(message: Dict[str, Any]):
    """Display a single message with appropriate styling"""
    role = message["role"]
    content = message["content"]
    timestamp = message.get("timestamp", datetime.now())
    
    if role == "user":
        # User message (right side)
        with st.chat_message("user", avatar="👤"):
            st.markdown(content)
            st.caption(f"Sent: {format_timestamp(timestamp)}")
    else:
        # Assistant message (left side)
        with st.chat_message("assistant", avatar="🤖"):
            st.markdown(content)
            if "tokens_used" in message:
                st.caption(f"Tokens: {message['tokens_used']} | {format_timestamp(timestamp)}")
            else:
                st.caption(f"{format_timestamp(timestamp)}")

def send_message(db, bedrock_client, selected_assistant, content: str, 
                temperature: float, max_tokens: int):
    """Send message to assistant and get response"""
    try:
        # Get or create conversation
        conversations = db.get_conversations(
            assistant_id=selected_assistant["id"],
            user_id="default_user"
        )
        
        if conversations:
            conversation = conversations[0]
        else:
            conversation = db.create_conversation(
                assistant_id=selected_assistant["id"],
                user_id="default_user"
            )
        
        # Create user message
        db.create_message(
            conversation_id=conversation["id"],
            role="user",
            content=content
        )
        
        # Get conversation history for context
        history = db.get_messages(
            conversation_id=conversation["id"],
            user_id="default_user",
            limit=int(st.secrets.get("CONVERSATION_HISTORY_LIMIT", "10")) * 2
        )
        
        formatted_messages = []
        for msg in history:
            formatted_messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Get response from Bedrock
        with st.spinner("Assistant is typing..."):
            response = bedrock_client.chat_completion(
                system_prompt=selected_assistant["instructions"],
                messages=formatted_messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=False
            )
        
        # Create assistant message
        assistant_message = db.create_message(
            conversation_id=conversation["id"],
            role="assistant",
            content=response["text"],
            tokens_used=response["tokens_used"]["total"]
        )
        
        # Update total tokens counter
        if "total_tokens" not in st.session_state:
            st.session_state.total_tokens = 0
        
        st.session_state.total_tokens += response["tokens_used"]["total"]
        
        st.success("Message sent successfully!")
        
    except Exception as e:
        st.error(f"Error sending message: {str(e)}")

def clear_chat_history(db, selected_assistant):
    """Clear chat history for selected assistant"""
    try:
        conversations = db.get_conversations(
            assistant_id=selected_assistant["id"],
            user_id="default_user"
        )
        
        for conversation in conversations:
            db.clear_messages(
                conversation_id=conversation["id"],
                user_id="default_user"
            )
        
        st.session_state.total_tokens = 0
        
    except Exception as e:
        st.error(f"Error clearing chat history: {str(e)}")

def export_chat_history(db, selected_assistant, format: str):
    """Export chat history in specified format"""
    try:
        conversations = db.get_conversations(
            assistant_id=selected_assistant["id"],
            user_id="default_user"
        )
        
        if not conversations:
            st.warning("No chat history to export")
            return
        
        conversation = conversations[0]
        messages = db.get_messages(
            conversation_id=conversation["id"],
            user_id="default_user"
        )
        
        if format == "text":
            export_text(db, selected_assistant, conversation, messages)
        elif format == "json":
            export_json(db, selected_assistant, conversation, messages)
        else:
            st.error("Invalid format")
            
    except Exception as e:
        st.error(f"Error exporting chat history: {str(e)}")

def export_text(db, selected_assistant, conversation, messages):
    """Export chat history as text"""
    lines = []
    lines.append(f"Conversation with: {selected_assistant['name']}")
    lines.append(f"Description: {selected_assistant['description']}")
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
    
    st.download_button(
        label="📥 Download Text File",
        data="\n".join(lines),
        file_name=f"chat_history_{selected_assistant['name']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        mime="text/plain",
        use_container_width=True
    )

def export_json(db, selected_assistant, conversation, messages):
    """Export chat history as JSON"""
    import json
    
    export_data = {
        "assistant": {
            "name": selected_assistant["name"],
            "description": selected_assistant["description"],
            "instructions": selected_assistant["instructions"]
        },
        "conversation_id": conversation["id"],
        "created_at": conversation["created_at"].isoformat(),
        "messages": []
    }
    
    for msg in messages:
        export_data["messages"].append({
            "id": msg["id"],
            "role": msg["role"],
            "content": msg["content"],
            "timestamp": msg["timestamp"].isoformat(),
            "tokens_used": msg.get("tokens_used", 0)
        })
    
    st.download_button(
        label="📥 Download JSON File",
        data=json.dumps(export_data, indent=2, default=str),
        file_name=f"chat_history_{selected_assistant['name']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json",
        use_container_width=True
    )

def format_timestamp(timestamp):
    """Format timestamp for display"""
    if isinstance(timestamp, str):
        try:
            timestamp = datetime.fromisoformat(timestamp)
        except:
            return timestamp
    
    if isinstance(timestamp, datetime):
        return timestamp.strftime("%H:%M:%S")
    
    return str(timestamp)