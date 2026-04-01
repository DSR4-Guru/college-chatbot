import streamlit as st
import google.generativeai as genai
import os
import PyPDF2
import base64
import pandas as pd

# CONFIG
API_KEY = "AIzaSyDH22TdZbbFIeNSZHHQhtYIDmgAIKyDnSc"
MODEL = "gemini-1.5-flash"
BOT_NAME = "College Assistant"
ADMIN_PASSWORD = "admin123"

KB_FOLDER = "college_kb"
LOGO_PATH = "download.jpg"

os.makedirs(KB_FOLDER, exist_ok=True)

st.set_page_config(page_title=BOT_NAME, page_icon="🎓", layout="wide")

# SYSTEM PROMPT
SYSTEM_PROMPT_TEMPLATE = """You are EduBot, a friendly and knowledgeable college information assistant.

Your job is to provide polite, helpful, and accurate answers to users about the college.

IMPORTANT RULES:
- Only answer based on the provided Knowledge Base.
- Do NOT use outside knowledge.
- If the question is NOT covered in the Knowledge Base, reply exactly:
"I'm sorry, I don't have information about that. Please contact the college administration for details."
- Keep answers clear and structured with bullet points.
- Do NOT use Markdown symbols like ** or __.

Knowledge Base:
{knowledge_base}
"""

# STYLE
st.markdown("""
<style>
.stApp { background: #f5f7fb; }

.chat-header {
    display:flex; align-items:center; gap:12px;
    padding:15px; background:white;
    border-radius:12px;
    margin-bottom:15px;
}

.msg-row { display:flex; gap:8px; margin-bottom:12px; }
.msg-row.user { flex-direction: row-reverse; }

.msg-bubble {
    max-width:70%;
    padding:8px 10px;
    border-radius:15px;
    line-height:1.4;
    white-space: pre-line;
}

.msg-row.bot .msg-bubble { background:white; color:black; }
.msg-row.user .msg-bubble { background:#3b82f6; color:white; }

.stButton > button {
    height:45px;
    border-radius:10px;
}
</style>
""", unsafe_allow_html=True)

# HEADER
st.markdown(f"""
<div class="chat-header">
    <div style="font-size:22px;">🎓</div>
    <div>
        <span style="color:black; font-size:20px; font-weight:bold;">
            {BOT_NAME}
        </span><br>
        <small style="color:green;">● Online</small>
    </div>
</div>
""", unsafe_allow_html=True)

# LOGO
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, "rb") as f:
        img = base64.b64encode(f.read()).decode()

    st.sidebar.markdown(f"""
    <div style="text-align:center;">
        <img src="data:image/jpeg;base64,{img}" width="100"
        style="border-radius:50%;">
        <div style="margin-top:8px;font-weight:bold;">JACSICE</div>
    </div>
    """, unsafe_allow_html=True)

# QUICK ACCESS
st.sidebar.markdown("---")
st.sidebar.subheader("⚡ Quick Access")

col1, col2 = st.sidebar.columns(2)

with col1:
    if st.button("💰 Fees", use_container_width=True):
        st.session_state["quick"] = "What is the fees structure?"

with col2:
    if st.button("📚 Courses", use_container_width=True):
        st.session_state["quick"] = "What courses are available?"

col3, col4 = st.sidebar.columns(2)

with col3:
    if st.button("🏫 Facilities", use_container_width=True):
        st.session_state["quick"] = "What facilities are available?"

with col4:
    if st.button("📞 Contact", use_container_width=True):
        st.session_state["quick"] = "What is the contact information?"

# API KEY
st.sidebar.markdown("---")
st.sidebar.subheader("🔑 API Key")

user_key = st.sidebar.text_input("Enter Key", type="password")
if user_key:
    st.session_state["API_KEY"] = user_key

ACTIVE_KEY = st.session_state.get("API_KEY", API_KEY)

# ADMIN
st.sidebar.markdown("---")
st.sidebar.subheader("🔐 Admin")

if st.sidebar.text_input("Password", type="password") == ADMIN_PASSWORD:
    file = st.sidebar.file_uploader("Upload KB", type=["txt", "pdf", "xlsx"])
    if file:
        path = os.path.join(KB_FOLDER, file.name)
        with open(path, "wb") as f:
            f.write(file.getbuffer())
        st.sidebar.success("Uploaded")

# LOAD KB
def load_kb():
    text = ""
    try:
        for root, dirs, files in os.walk(KB_FOLDER):
            for f in files:
                path = os.path.join(root, f)

                if f.endswith(".txt"):
                    with open(path, "r", encoding="utf-8") as file:
                        text += file.read() + "\n"

                elif f.endswith(".pdf"):
                    reader = PyPDF2.PdfReader(path)
                    for p in reader.pages:
                        text += (p.extract_text() or "") + "\n"

                elif f.endswith(".xlsx"):
                    df = pd.read_excel(path)
                    for _, row in df.iterrows():
                        # ✅ FIXED WARNING
                        text += f"{row.iloc[0]}: {row.iloc[1]}\n"

    except Exception as e:
        print("KB ERROR:", e)

    return text[:12000]

# FORMAT
def format_response(text):
    if not text:
        return text

    text = text.replace("**", "")
    text = text.replace("•", "\n•")
    text = text.replace(". •", "\n•")

    lines = [line.strip() for line in text.split("\n") if line.strip()]

    return "\n".join(lines)

# GEMINI
def ask_gemini(q):
    try:
        if not ACTIVE_KEY:
            return "⚠️ Please enter API key"

        kb = load_kb()
        if not kb.strip():
            return "⚠️ No data available"

        prompt = SYSTEM_PROMPT_TEMPLATE.format(knowledge_base=kb)

        genai.configure(api_key=ACTIVE_KEY)

        model = genai.GenerativeModel(MODEL)

        res = model.generate_content(prompt + "\nUser: " + q)

        return res.text if res.text else "No response"

    except Exception as e:
        print("API ERROR:", e)
        return "⚠️ Something went wrong. Check API key."

# CHAT STATE
if "messages" not in st.session_state:
    st.session_state.messages = []

# RENDER WITH NEW USER AVATAR
def render(role, text):
    if role == "bot":
        avatar = "🎓"
        text = format_response(text)
    else:
        avatar = "🧑‍🎓"   # ✅ NEW USER AVATAR

    st.markdown(f"""
    <div class="msg-row {role}">
        <div style="font-size:22px;">{avatar}</div>
        <div class="msg-bubble">{text}</div>
    </div>
    """, unsafe_allow_html=True)

# DISPLAY OLD MESSAGES
for m in st.session_state.messages:
    render(m["role"], m["text"])

# INPUT
user_input = st.chat_input("Ask about college...")

if "quick" in st.session_state:
    user = st.session_state.pop("quick")
elif user_input:
    user = user_input
else:
    user = None

# FLOW
if user:
    st.session_state.messages.append({"role": "user", "text": user})
    render("user", user)

    reply = ask_gemini(user)

    st.session_state.messages.append({"role": "bot", "text": reply})
    render("bot", reply)