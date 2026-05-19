import streamlit as st
from groq import Groq
import sqlite3
from gtts import gTTS
import tempfile
from streamlit_mic_recorder import mic_recorder
from reportlab.platypus import SimpleDocTemplate, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
import os

# ---------------- PAGE CONFIG ----------------
st.set_page_config(page_title="Sanaa AI", page_icon="🤖", layout="wide")

# ---------------- SESSION STATE ----------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "messages" not in st.session_state:
    st.session_state.messages = []

# ======================================================
# 🔐 LOGIN PAGE
# ======================================================
if not st.session_state.logged_in:

    st.markdown("""
    <style>
    /* Soft Mint Background */
    .stApp {
        background: #e6f7f1;
        color: #1f2937;
    }

    
    /* Inputs */
    .stTextInput input {
        border-radius: 12px;
        border: 2px solid #10b981;
    }

    /* Button */
    .stButton>button {
        width: 100%;
        border-radius: 12px;
        height: 45px;
        font-size: 16px;
        background: linear-gradient(135deg, #059669, #10b981);
        color: white;
        font-weight: 600;
        border: none;
    }

    /* Animation */
    @keyframes fadeIn {
        from {opacity: 0; transform: translateY(15px);}
        to {opacity: 1; transform: translateY(0);}
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="login-box">', unsafe_allow_html=True)
    st.markdown("## 𝒲𝑒𝓁𝒸𝑜𝓂𝑒 𝓉𝑜 𝒵𝑒𝓃𝓋𝒾𝒶 🌿")
    

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    st.markdown("###                          Login to Continue                  stre")
    if st.button("Login"):
        if username == "admin" and password == "2804":
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Invalid Credentials")

    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()
# ======================================================
# 🤖 CHATBOT PAGE (Only after login)
# ======================================================

# ---------- MINT THEME ----------
st.markdown("""
<style>
.stApp {
    background: #e6f7f1;
    color: #1f2937;
}
.stChatMessage[data-testid="stChatMessage-user"] {
    background: linear-gradient(135deg, #059669, #10b981);
    color: white !important;
    border-radius: 18px;
    padding: 14px;
}
.stChatMessage[data-testid="stChatMessage-assistant"] {
    background: white;
    border-left: 6px solid #059669;
    border-radius: 18px;
    padding: 14px;
}
.stButton > button {
    background: linear-gradient(135deg, #059669, #10b981);
    color: white;
    border-radius: 12px;
}
</style>
""", unsafe_allow_html=True)

st.title("🌿 𝒵𝑒𝓃𝓋𝒾𝒶")

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.header("⚙ Settings")

    model = st.selectbox(
        "Model",
        ["llama-3.1-8b-instant", "llama-3.1-70b-versatile"]
    )

    if st.button("🗑 Clear Chat"):
        st.session_state.messages = []
        st.rerun()

# ---------------- DATABASE ----------------
conn = sqlite3.connect("memory.db", check_same_thread=False)
c = conn.cursor()
c.execute("CREATE TABLE IF NOT EXISTS chat(role TEXT, content TEXT)")
conn.commit()

# ---------------- API KEY (SAFE WAY) ----------------
api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    st.error("⚠ Please set GROQ_API_KEY in environment variables")
    st.stop()

client = Groq(api_key=api_key)

# ---------------- SHOW OLD MESSAGES ----------------
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# ---------------- CHAT INPUT ----------------
if prompt := st.chat_input("Type your message..."):

    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    c.execute("INSERT INTO chat VALUES (?,?)", ("user", prompt))
    conn.commit()

    with st.chat_message("assistant"):
        placeholder = st.empty()
        full_response = ""

        stream = client.chat.completions.create(
            model=model,
            messages=st.session_state.messages,
            stream=True
        )

        for chunk in stream:
            content = chunk.choices[0].delta.content or ""
            full_response += content
            placeholder.markdown(full_response + "▌")

        placeholder.markdown(full_response)

    st.session_state.messages.append(
        {"role": "assistant", "content": full_response}
    )
    c.execute("INSERT INTO chat VALUES (?,?)", ("assistant", full_response))
    conn.commit()

    # Text to Speech
    tts = gTTS(full_response)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tts.save(tmp.name)
    st.audio(tmp.name)

# ---------------- DOWNLOAD PDF ----------------
if st.button("💾 Download Chat as PDF"):
    pdf_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    doc = SimpleDocTemplate(pdf_file.name)
    styles = getSampleStyleSheet()
    elements = []

    for msg in st.session_state.messages:
        elements.append(
            Paragraph(f"{msg['role']}: {msg['content']}", styles["Normal"])
        )

    doc.build(elements)

    with open(pdf_file.name, "rb") as f:
        st.download_button("Download PDF", f, file_name="chat.pdf")