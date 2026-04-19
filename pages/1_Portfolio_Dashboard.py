import streamlit as st

st.set_page_config(page_title="Portfolio Dashboard", page_icon="📊", layout="wide")

# Re-export the main dashboard from app logic
# Streamlit auto-routes app.py as the home page; this page links back
st.markdown("## 📊 Portfolio Dashboard")
st.info("The Portfolio Dashboard is your **home page**. Click **Transformation Office** at the top of the sidebar to return to it.")
st.page_link("app.py", label="Go to Portfolio Dashboard", icon="🏠")
