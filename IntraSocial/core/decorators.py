import functools
import streamlit as st

def login_required(func):
    """Decorator ensuring a valid user session exists before executing protected UI or data actions."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        if "current_user" not in st.session_state or st.session_state["current_user"] is None:
            st.warning("Authentication required. Please log in to access this feature.")
            st.stop()
        return func(*args, **kwargs)
    return wrapper

def role_required(required_role: str):
    """Decorator enforcing role-based access control (e.g., admin moderation privileges)."""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            user = st.session_state.get("current_user")
            if not user or user.get("role") != required_role:
                st.error(f"Access denied. '{required_role}' privileges required.")
                return None
            return func(*args, **kwargs)
        return wrapper
    return decorator