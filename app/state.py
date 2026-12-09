"""Keep settings when a visitor moves between pages.

Streamlit forgets a control's value as soon as a page doesn't draw it. Controls here take their
default from `keep`, and `restore` runs before every page to hold on to the values.
"""
import streamlit as st


def keep(key, default):
    """Use as key=keep("name", default) instead of passing the control a default value."""
    st.session_state.setdefault("_kept", set()).add(key)
    st.session_state.setdefault(key, default)
    return key


def restore():
    for key in st.session_state.get("_kept", set()):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
