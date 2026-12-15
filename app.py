
import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import pyttsx3
import tempfile
import os
from pathlib import Path


# =====================================
# PAGE SETTINGS
# =====================================

st.set_page_config(
    page_title="Naks AI",
    page_icon="🤖",
    layout="centered"
)


# =====================================
# THEME SETTINGS
# =====================================

if "theme" not in st.session_state:
    st.session_state.theme = "Dark"

with st.sidebar:
    st.title("🤖 Naks")
    st.subheader("Settings")

    theme = st.radio(
        "Choose appearance",
        ["Dark", "Light"],
        index=["Dark", "Light"].index(st.session_state.theme)
    )

    st.session_state.theme = theme

    st.divider()

    if st.button("➕ New Chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_message_id = None
        st.rerun()

    st.caption("Your personal AI assistant")


# =====================================
# THEME COLORS
# =====================================

if st.session_state.theme == "Dark":
    background = "#171717"
    surface = "#242424"
    text_color = "#F5F5F5"
    secondary_text = "#AAAAAA"
    border_color = "#444444"
else:
    background = "#FFFFFF"
    surface = "#F5F5F5"
    text_color = "#202020"
    secondary_text = "#666666"
    border_color = "#DDDDDD"


# =====================================
# APPLY THEME
# =====================================

st.markdown(f"""
<style>

.stApp {{
    background-color: {background};
    color: {text_color};
}}

[data-testid="stHeader"] {{
    background: {background};
}}

[data-testid="stSidebar"] {{
    background-color: {surface};
}}

.main .block-container {{
    max-width: 850px;
    padding-top: 2rem;
    padding-bottom: 2rem;
}}

h1, h2, h3, p, label {{
    color: {text_color};
}}

[data-testid="stChatMessage"] {{
    background-color: {surface};
    border: 1px solid {border_color};
    border-radius: 15px;
    padding: 15px;
    margin-bottom: 12px;
}}

.stButton button {{
    border-radius: 10px;
}}

hr {{
    border-color: {border_color};
}}

</style>
""", unsafe_allow_html=True)


# =====================================
# CUSTOM MESSAGE INPUT
# =====================================

COMPONENT_DIR = Path(__file__).parent / "voice_input_component"

chat_input_component = components.declare_component(
    "chat_input_with_voice",
    path=str(COMPONENT_DIR)
)


# =====================================
# GROQ CONNECTION
# =====================================

client = Groq(
    api_key=st.secrets["GROQ_API_KEY"]
)

MODEL = "openai/gpt-oss-120b"


# =====================================
# SESSION STATE
# =====================================

if "messages" not in st.session_state:
    st.session_state.messages = []

if "last_message_id" not in st.session_state:
    st.session_state.last_message_id = None


# =====================================
# TEXT TO SPEECH
# =====================================

def generate_voice(text):

    fd, audio_path = tempfile.mkstemp(suffix=".wav")
    os.close(fd)

    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 170)

        engine.save_to_file(text, audio_path)
        engine.runAndWait()
        engine.stop()

        with open(audio_path, "rb") as file:
            audio_bytes = file.read()

        return audio_bytes

    finally:
        if os.path.exists(audio_path):
            os.remove(audio_path)


# =====================================
# CHAT HEADER
# =====================================

st.title("🤖 My AI Chatbot")
st.caption("Ask anything. Your AI assistant is ready.")


# =====================================
# DISPLAY CHAT HISTORY
# =====================================

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("audio"):
            st.audio(
                message["audio"],
                format="audio/wav"
            )


# =====================================
# MESSAGE BOX AFTER CHAT
# =====================================

st.divider()

message_data = chat_input_component(
    placeholder="Message your AI...",
    theme=st.session_state.theme,
    key="chat_input"
)


# =====================================
# PROCESS NEW MESSAGE
# =====================================

if isinstance(message_data, dict):

    prompt = message_data.get("text", "").strip()
    message_id = message_data.get("id")

    if (
        prompt
        and message_id
        and message_id != st.session_state.last_message_id
    ):

        st.session_state.last_message_id = message_id

        st.session_state.messages.append({
            "role": "user",
            "content": prompt
        })

        try:

            api_messages = [
                {
                    "role": msg["role"],
                    "content": msg["content"]
                }
                for msg in st.session_state.messages
            ]

            with st.spinner("🤖 AI is thinking..."):

                response = client.chat.completions.create(
                    model=MODEL,
                    messages=api_messages
                )

                answer = response.choices[0].message.content

            assistant_message = {
                "role": "assistant",
                "content": answer
            }

            try:
                audio_bytes = generate_voice(answer)
                assistant_message["audio"] = audio_bytes

            except Exception as voice_error:
                st.warning(f"Voice output error: {voice_error}")

            st.session_state.messages.append(assistant_message)

        except Exception as error:

            st.session_state.messages.append({
                "role": "assistant",
                "content": f"AI Error: {error}"
            })

        st.rerun()
