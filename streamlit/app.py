"""
Streamlit Application for Custom GPT Platform
--------------------------------------------
Main entry point for the Streamlit application with UI components.
"""

import os
import logging
import streamlit as st
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Set page configuration
st.set_page_config(
    page_title="Custom GPT Platform",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .stApp {
        background-color: #f8f9fa;
    }
    
    .stSidebar {
        background-color: #ffffff;
        border-right: 1px solid #e5e7eb;
    }
    
    .stButton > button {
        border-radius: 8px;
        font-weight: 500;
    }
    
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        border-radius: 8px;
    }
    
    .stChatMessage {
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
    
    .user-message {
        background-color: #3b82f6;
        color: white;
        margin-left: 2rem;
    }
    
    .assistant-message {
        background-color: #f3f4f6;
        margin-right: 2rem;
    }
    
    .css-1d391kg {
        padding-top: 2rem;
    }
    
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #1f2937;
        font-weight: 600;
    }
    
    .stMarkdown p {
        color: #4b5563;
    }
    
    .metric-container {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 1rem;
    }
    
    .metric-container h3 {
        color: white !important;
        margin-bottom: 0.5rem;
    }
    
    .metric-container .metric-value {
        font-size: 2rem;
        font-weight: 700;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

# Import components
from components.sidebar import (
    show_assistant_management,
    show_assistant_form,
    show_edit_assistant_form
)
from components.chat import show_chat_interface

# Import database and Bedrock client
try:
    from database import db
    from bedrock_client import bedrock_client
    logger.info("Database and Bedrock client initialized successfully")
except Exception as e:
    logger.error(f"Initialization failed: {e}")
    st.error(f"Application initialization failed: {str(e)}")
    st.stop()

# ==================== Session State Management ====================

def initialize_session_state():
    """Initialize session state variables"""
    if "selected_assistant" not in st.session_state:
        st.session_state.selected_assistant = None
    
    if "show_create_form" not in st.session_state:
        st.session_state.show_create_form = False
    
    if "show_edit_form" not in st.session_state:
        st.session_state.show_edit_form = False
    
    if "current_edit_assistant" not in st.session_state:
        st.session_state.current_edit_assistant = None
    
    if "total_tokens" not in st.session_state:
        st.session_state.total_tokens = 0

def set_selected_assistant(assistant):
    """Set selected assistant in session state"""
    st.session_state.selected_assistant = assistant

# ==================== Main Application ====================

def main():
    """Main application function"""
    initialize_session_state()
    
    # Sidebar navigation
    with st.sidebar:
        show_assistant_management(
            db,
            st.session_state.selected_assistant,
            set_selected_assistant
        )
    
    # Main content area
    if st.session_state.show_create_form:
        show_assistant_form(db)
    elif st.session_state.show_edit_form and st.session_state.current_edit_assistant:
        show_edit_assistant_form(
            db,
            st.session_state.current_edit_assistant
        )
    else:
        show_chat_interface(
            db,
            bedrock_client,
            st.session_state.selected_assistant
        )

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Application error: {e}", exc_info=True)
        st.error(f"Application error: {str(e)}")
        st.stop()