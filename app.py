import streamlit as st
from page_metadata import run_metadata_editor
from page_security import run_security_inspector

st.set_page_config(page_title="Metadata Pro Suite", page_icon="🛡️", layout="wide", initial_sidebar_state="expanded")

# --- FORENSIC DASHBOARD CSS ---
st.markdown("""
<style>
    /* Global Font: Monospace for technical feel */
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;700&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'JetBrains Mono', 'Courier New', monospace;
    }
    
    /* Background & Dashboard Container */
    .stApp {
        background-color: #0e0e1e; /* Deep Tech Blue/Black */
        color: #e0e0e0;
    }
    
    /* Custom Scrollbar - Cyber Theme */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: #0e0e1e;
        border-radius: 5px;
    }
    
    ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #00d4ff 0%, #0066ff 100%);
        border-radius: 5px;
        border: 2px solid #0e0e1e;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: linear-gradient(180deg, #00e5ff 0%, #0077ff 100%);
        box-shadow: 0 0 10px rgba(0, 212, 255, 0.5);
    }
    
    /* Firefox Scrollbar */
    * {
        scrollbar-width: thin;
        scrollbar-color: #00d4ff #0e0e1e;
    }
    
    /* Custom Cursor - Tech Theme with Neon Glow */
    * {
        cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><defs><filter id="glow"><feGaussianBlur stdDeviation="1.5" result="coloredBlur"/><feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><path fill="%2300e5ff" d="M3 3l8 19 3-8.5 8.5-3L3 3z" filter="url(%23glow)"/><path fill="%23fff" d="M3 3l8 19 3-8.5 8.5-3L3 3z" opacity="0.6"/></svg>'), auto;
    }
    
    button, a, .stButton, .stDownloadButton, [role="button"] {
        cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><defs><filter id="glow2"><feGaussianBlur stdDeviation="1.5" result="coloredBlur"/><feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><circle cx="14" cy="14" r="11" fill="none" stroke="%2300e5ff" stroke-width="2" filter="url(%23glow2)"/><path fill="%2300e5ff" d="M11 8L9.5 9.5 15 15l-5.5 5.5L11 22l8-8z" filter="url(%23glow2)"/></svg>'), pointer;
    }
    
    input, textarea, select {
        cursor: url('data:image/svg+xml;utf8,<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 28 28"><defs><filter id="glow3"><feGaussianBlur stdDeviation="1.5" result="coloredBlur"/><feMerge><feMergeNode in="coloredBlur"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs><line x1="14" y1="5" x2="14" y2="23" stroke="%2300e5ff" stroke-width="2.5" filter="url(%23glow3)"/><line x1="9" y1="5" x2="19" y2="5" stroke="%2300e5ff" stroke-width="2.5" filter="url(%23glow3)"/><line x1="9" y1="23" x2="19" y2="23" stroke="%2300e5ff" stroke-width="2.5" filter="url(%23glow3)"/></svg>'), text;
    }
    
    
    
    
    /* Sidebar styling - Modern Dashboard Style */
    section[data-testid="stSidebar"] {
        background-color: #0d0d1a; /* Darker than main bg */
        border-right: 1px solid #1e293b;
        padding-top: 0.5rem;
    }
    
    section[data-testid="stSidebar"] > div {
        background-color: #0d0d1a;
    }
    
    /* Sidebar Radio Buttons (Mode Selector) */
    section[data-testid="stSidebar"] .stRadio > label {
        background-color: transparent;
        padding: 10px 15px;
        border-radius: 8px;
        transition: all 0.3s ease;
        cursor: pointer;
        display: block;
        color: #94a3b8;
        font-weight: 500;
        margin-bottom: 8px;
    }
    
    section[data-testid="stSidebar"] .stRadio > label:hover {
        background-color: #1e293b;
        color: #00d4ff;
    }
    
    /* Selected radio button */
    section[data-testid="stSidebar"] .stRadio > label[data-baseweb="radio"] input:checked ~ div {
        background-color: #00d4ff !important;
        color: #000 !important;
        border-radius: 8px;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.4);
    }
    
    /* Sidebar Headers */
    section[data-testid="stSidebar"] h1 {
        color: #00d4ff;
        font-size: 1.3em;
        border-left: none;
        padding-left: 0;
        margin-bottom: 1.5rem !important;
        text-align: center;
    }
    
    /* Sidebar Tabs */
    section[data-testid="stSidebar"] .stTabs {
        background-color: #0d0d1a;
    }
    
    section[data-testid="stSidebar"] .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: #1a1a2e;
        padding: 4px;
        border-radius: 8px;
    }
    
    section[data-testid="stSidebar"] .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: #64748b;
        border-radius: 6px;
        padding: 8px 12px;
        font-weight: 500;
    }
    
    section[data-testid="stSidebar"] .stTabs [data-baseweb="tab"]:hover {
        background-color: #1e293b;
        color: #94a3b8;
    }
    
    section[data-testid="stSidebar"] .stTabs [aria-selected="true"] {
        background-color: #00d4ff !important;
        color: #000 !important;
    }
    
    /* Sidebar Expanders */
    section[data-testid="stSidebar"] .streamlit-expanderHeader {
        background-color: #1a1a2e;
        border: 1px solid #2d3748;
        border-radius: 8px;
        color: #cbd5e1;
        padding: 12px 16px;
        font-weight: 500;
    }
    
    section[data-testid="stSidebar"] .streamlit-expanderHeader:hover {
        background-color: #1e293b;
        border-color: #00d4ff;
        color: #00d4ff;
    }
    
    section[data-testid="stSidebar"] .streamlit-expanderContent {
        background-color: #0f172a;
        border: 1px solid #2d3748;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 12px;
    }
    
    /* Sidebar Dividers */
    section[data-testid="stSidebar"] hr {
        border-color: #1e293b;
        margin: 1.5rem 0;
    }
    
    /* Sidebar File Uploader */
    section[data-testid="stSidebar"] .stFileUploader {
        background-color: #1a1a2e;
        border: 1px dashed #334155;
        border-radius: 8px;
        padding: 1rem;
    }
    
    section[data-testid="stSidebar"] .stFileUploader:hover {
        border-color: #00d4ff;
        background-color: #1e293b;
    }
    
    /* Mode Toggle Switch */
    section[data-testid="stSidebar"] .stCheckbox {
        display: flex;
        justify-content: center;
        margin-bottom: 1.5rem;
        width: 100%;
        padding: 0 0.5rem;
    }
    
    section[data-testid="stSidebar"] .stCheckbox > label {
        background-color: #1a1a2e;
        padding: 12px 20px;
        border-radius: 8px;
        border: 1px solid #2d3748;
        transition: all 0.3s ease;
        cursor: pointer;
        font-weight: 500;
        color: #94a3b8;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 10px;
        width: 100%;
        text-align: center;
    }
    
    section[data-testid="stSidebar"] .stCheckbox > label:hover {
        border-color: #00d4ff;
        background-color: #1e293b;
        color: #00d4ff;
    }
    
    section[data-testid="stSidebar"] .stCheckbox input:checked ~ label {
        background-color: #00d4ff;
        color: #000;
        border-color: #00d4ff;
        box-shadow: 0 0 15px rgba(0, 212, 255, 0.4);
    }
    
    
    
    /* HUD-style Borders for Cards/Expanders */
    .streamlit-expanderHeader {
        background-color: #16213e;
        border: 1px solid #00d4ff; /* Cyan Accent */
        border-radius: 0px;
        color: #00d4ff;
    }
    .streamlit-expanderContent {
        border-left: 1px solid #00d4ff;
        border-right: 1px solid #00d4ff;
        border-bottom: 1px solid #00d4ff;
        background-color: #0f172a;
        margin-bottom: 10px;
    }
    
    /* Button Styling: Ghost/Outline Style */
    .stButton > button {
        background-color: transparent;
        color: #00d4ff;
        border: 1px solid #00d4ff;
        border-radius: 0px;
        padding: 5px 15px;
        transition: all 0.3s;
    }
    .stButton > button:hover {
        background-color: #00d4ff;
        color: #000;
        box-shadow: 0 0 10px #00d4ff;
    }
    
    /* Download Button: Warning Color */
    .stDownloadButton > button {
        background-color: transparent;
        color: #ffaa00;
        border: 1px solid #ffaa00;
        border-radius: 0px;
    }
    .stDownloadButton > button:hover {
        background-color: #ffaa00;
        color: #000;
        box-shadow: 0 0 10px #ffaa00;
    }
    
    /* Inputs: Minimalist */
    .stTextInput > div > div > input {
        background-color: #0f172a;
        color: #fff;
        border: 1px solid #333;
        border-radius: 0px;
    }
    .stTextInput > div > div > input:focus {
        border-color: #00d4ff;
    }
    
    /* Headers - Improved Spacing */
    h1, h2, h3 {
        color: #fff;
        text-transform: uppercase;
        border-left: none;
        padding-left: 0;
        margin-top: 30px !important;
        margin-bottom: 20px !important;
        letter-spacing: 1px;
        text-align: center;
    }
    
    h1 { 
        margin-top: 10px !important;
        font-size: 2em;
        font-weight: 300;
        color: #64748b;
    }

    /* Text Rhythm */
    p, li, .stMarkdown {
        line-height: 1.6;
        margin-bottom: 15px;
    }
    
    /* Spacing between widgets */
    .stTextInput, .stNumberInput, .stSelectbox, .stFileUploader {
        margin-bottom: 20px;
    }

    /* Data Tables (Dataframe) */
    .stDataFrame {
        border: 1px solid #333;
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)




# --- SIDEBAR: Logo and Mode Selector ---
with st.sidebar:
    # Logo Area
    st.markdown("""
    <div style="text-align: center; padding: 0.5rem 0 1.5rem 0; border-bottom: 1px solid #1e293b; margin-bottom: 1.5rem;">
        <div style="background: linear-gradient(135deg, #00d4ff 0%, #0066ff 100%); padding: 15px 20px; border-radius: 8px; box-shadow: 0 4px 15px rgba(0, 212, 255, 0.3);">
            <h2 style="margin: 0; color: #000; font-size: 1.4em; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; border-left: none; padding-left: 0; text-align: center;">METADATA PRO SUITE</h2>
            <p style="margin: 5px 0 0 0; color: #000; font-size: 0.7em; font-weight: 500; opacity: 0.8;">Forensic Edition v2.0</p>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Mode Selector - Toggle Switch
    st.markdown("""
    <div style="text-align: center; margin-bottom: 1rem;">
        <p style="color: #94a3b8; font-size: 0.75em; margin-bottom: 0.5rem; text-transform: uppercase; letter-spacing: 1px;">Mode</p>
    </div>
    """, unsafe_allow_html=True)
    
    security_mode = st.toggle("Security Inspector", value=False, key="mode_toggle", help="Toggle between Metadata Editor and Security Inspector")

if security_mode:
    run_security_inspector()
else:
    run_metadata_editor()
