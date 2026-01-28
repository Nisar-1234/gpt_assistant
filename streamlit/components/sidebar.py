"""
Sidebar Component for Streamlit App
----------------------------------
Provides UI for assistant management and navigation.
"""

import streamlit as st
from typing import List, Dict, Any

# ==================== Assistant Templates ====================

ASSISTANT_TEMPLATES = [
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

def show_assistant_management(
    db, 
    selected_assistant, 
    set_selected_assistant
):
    """Display assistant management sidebar"""
    st.sidebar.header("🤖 My Assistants")
    
    # Create new assistant button
    if st.sidebar.button("➕ Create New Assistant"):
        st.session_state.show_create_form = True
        st.session_state.show_edit_form = False
        st.session_state.current_edit_assistant = None
    
    st.sidebar.markdown("---")
    
    # List assistants
    try:
        assistants = db.get_assistants(user_id="default_user")
        
        if assistants:
            st.sidebar.subheader("Your Assistants")
            
            for assistant in assistants:
                col1, col2 = st.sidebar.columns([3, 1])
                
                with col1:
                    if st.button(
                        assistant["name"],
                        key=f"assistant_{assistant['id']}",
                        help=assistant["description"]
                    ):
                        set_selected_assistant(assistant)
                        st.session_state.show_create_form = False
                        st.session_state.show_edit_form = False
                
                with col2:
                    with st.popover("⚙️"):
                        if st.button("Edit", key=f"edit_{assistant['id']}"):
                            st.session_state.current_edit_assistant = assistant
                            st.session_state.show_edit_form = True
                            st.session_state.show_create_form = False
                        
                        if st.button(
                            "Delete",
                            key=f"delete_{assistant['id']}",
                            type="primary",
                            help="Delete this assistant and all its conversations"
                        ):
                            if st.confirm(f"Are you sure you want to delete '{assistant['name']}'?"):
                                db.delete_assistant(
                                    assistant_id=assistant["id"],
                                    user_id="default_user"
                                )
                                st.success(f"Assistant '{assistant['name']}' deleted successfully")
                                st.rerun()
                        
                        if st.button("Share", key=f"share_{assistant['id']}"):
                            st.info("Share functionality coming soon!")
                        
                        if st.button("Duplicate", key=f"duplicate_{assistant['id']}"):
                            st.info("Duplicate functionality coming soon!")
        
        # Show template selector if no assistants
        else:
            st.sidebar.info("📋 No assistants yet. Create one or use a template!")
            st.sidebar.markdown("---")
            st.sidebar.subheader("Quick Templates")
            
            if st.sidebar.button("🚀 Use Insurance Claims Analyst"):
                create_assistant_from_template(db, 0)
            
            if st.sidebar.button("💻 Use Code Reviewer"):
                create_assistant_from_template(db, 1)
            
            if st.sidebar.button("👥 Use HR Policy Assistant"):
                create_assistant_from_template(db, 2)
            
            if st.sidebar.button("💰 Use Sales Assistant"):
                create_assistant_from_template(db, 3)
            
            if st.sidebar.button("🎯 Use Customer Support"):
                create_assistant_from_template(db, 4)
        
    except Exception as e:
        st.sidebar.error(f"Error loading assistants: {str(e)}")
    
    st.sidebar.markdown("---")
    
    # App settings
    st.sidebar.subheader("⚙️ Settings")
    
    # Theme toggle
    if "theme" not in st.session_state or st.session_state.theme not in ["Light", "Dark"]:
        st.session_state.theme = "Light"
    
    theme = st.sidebar.radio(
        "Theme",
        ["Light", "Dark"],
        key="theme"
    )
    
    st.sidebar.markdown("---")
    
    # Token usage counter
    if selected_assistant and "total_tokens" in st.session_state:
        st.sidebar.metric("Total Tokens Used", st.session_state.total_tokens)
    
    # App info
    st.sidebar.info(
        """
        📚 **About Custom GPT Platform**
        
        Create, manage, and chat with custom AI assistants powered by 
        AWS Bedrock Claude 3.5 Sonnet.
        
        **Version**: 1.0.0
        """
    )

def show_assistant_form(db, template_index: int = -1):
    """Show assistant creation form"""
    st.subheader("Create New Assistant")
    
    with st.form("assistant_form"):
        name = st.text_input("Name", placeholder="Enter assistant name")
        description = st.text_area("Description", placeholder="Enter assistant description", height=60)
        
        # Template selector
        template = st.selectbox(
            "Choose a template (optional)",
            ["None"] + [t["name"] for t in ASSISTANT_TEMPLATES],
            index=0,
            help="Select a template to pre-fill instructions"
        )
        
        # Set default instructions based on template
        default_instructions = ""
        if template != "None":
            template_idx = [t["name"] for t in ASSISTANT_TEMPLATES].index(template)
            default_instructions = ASSISTANT_TEMPLATES[template_idx]["instructions"]
        
        instructions = st.text_area(
            "Custom Instructions (System Prompt)",
            value=default_instructions,
            placeholder="Enter custom instructions for your assistant...",
            height=200
        )
        
        is_shared = st.checkbox("Make this assistant public")
        
        col1, col2 = st.columns(2)
        
        with col1:
            submit_button = st.form_submit_button("Create Assistant", type="primary")
        
        with col2:
            cancel_button = st.form_submit_button("Cancel")
        
        if cancel_button:
            st.session_state.show_create_form = False
            st.rerun()
        
        if submit_button:
            if not name.strip():
                st.error("Assistant name is required")
            elif not instructions.strip():
                st.error("Custom instructions are required")
            else:
                try:
                    assistant = db.create_assistant(
                        user_id="default_user",
                        name=name.strip(),
                        description=description.strip(),
                        instructions=instructions.strip(),
                        is_shared=is_shared
                    )
                    
                    st.success(f"Assistant '{name}' created successfully!")
                    st.session_state.show_create_form = False
                    st.session_state.selected_assistant = assistant
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"Error creating assistant: {str(e)}")

def show_edit_assistant_form(db, assistant):
    """Show assistant edit form"""
    st.subheader("Edit Assistant")
    
    with st.form("edit_assistant_form"):
        name = st.text_input("Name", value=assistant["name"])
        description = st.text_area("Description", value=assistant["description"], height=60)
        instructions = st.text_area("Custom Instructions", value=assistant["instructions"], height=200)
        is_shared = st.checkbox("Make this assistant public", value=assistant.get("is_shared", False))
        
        col1, col2 = st.columns(2)
        
        with col1:
            save_button = st.form_submit_button("Save Changes", type="primary")
        
        with col2:
            cancel_button = st.form_submit_button("Cancel")
        
        if cancel_button:
            st.session_state.show_edit_form = False
            st.session_state.current_edit_assistant = None
            st.rerun()
        
        if save_button:
            if not name.strip():
                st.error("Assistant name is required")
            elif not instructions.strip():
                st.error("Custom instructions are required")
            else:
                try:
                    updated = db.update_assistant(
                        assistant_id=assistant["id"],
                        user_id="default_user",
                        updates={
                            "name": name.strip(),
                            "description": description.strip(),
                            "instructions": instructions.strip(),
                            "is_shared": is_shared
                        }
                    )
                    
                    st.success("Assistant updated successfully!")
                    st.session_state.show_edit_form = False
                    st.session_state.current_edit_assistant = None
                    st.session_state.selected_assistant = updated
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"Error updating assistant: {str(e)}")

def create_assistant_from_template(db, template_index: int):
    """Create assistant from template"""
    try:
        template = ASSISTANT_TEMPLATES[template_index]
        assistant = db.create_assistant(
            user_id="default_user",
            name=template["name"],
            description=template["description"],
            instructions=template["instructions"],
            is_shared=False
        )
        
        st.success(f"Created assistant: {template['name']}")
        st.session_state.selected_assistant = assistant
        st.session_state.show_create_form = False
        st.rerun()
        
    except Exception as e:
        st.error(f"Error creating assistant from template: {str(e)}")