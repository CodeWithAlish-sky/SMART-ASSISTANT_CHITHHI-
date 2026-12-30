"""Web interface. Run with:  streamlit run app.py"""
import hmac
import os

import streamlit as st

from assistant import memory, rag
from assistant.agent import run_agent
from assistant.config import env
from assistant.llm import providers
from assistant.research import research
from assistant.ui import AVATARS, apply_theme, header, mood_for, widgets
from assistant.voice import GREETING, speak, strip_wake_word, transcribe

st.set_page_config(page_title="Chitthi", page_icon="🤖")
apply_theme()

# On Streamlit Community Cloud the keys come from "Secrets", not from .env
try:
    os.environ.update({k: v for k, v in st.secrets.items() if isinstance(v, str)})
except FileNotFoundError:
    pass  # running locally without a secrets file

# Set APP_PASSWORD before sharing a deployed app: visitors use your free quota
if password := env("APP_PASSWORD"):
    typed = st.text_input("Password", type="password")
    if not hmac.compare_digest(typed.encode(), password.encode()):
        st.stop()

active = providers()
if not active:
    st.error("No API key found. Copy .env.example to .env, add a key, then restart.")
    st.stop()

with st.sidebar:
    st.caption("Models: " + " → ".join(f"{p.name} ({p.model})" for p in active))
    mode = st.radio("Mode", ["Chat agent", "Deep research"])
    voice_on = st.toggle("🔊 Speak answers", value=True)
    voice_style = st.selectbox("Voice", ["Cute child", "Normal"])
    language = st.selectbox("Reply language", ["Auto", "Hinglish", "Hindi", "English"])
    widgets_on = st.toggle("🧸 Movable widgets", value=True)
    st.subheader("✅ To-do")
    if new_task := st.text_input("New task", key="new_task", placeholder="Type and press Enter"):
        if new_task != st.session_state.get("last_task"):
            memory.add_task(new_task)
            st.session_state.last_task = new_task
    for task in memory.open_tasks():
        if st.checkbox(task, key=f"task-{task}"):
            memory.finish_task(task)
            st.rerun()
    files = st.file_uploader("Your documents", type=["pdf", "txt", "md"],
                             accept_multiple_files=True)
    if files and st.button("Add documents"):
        for f in files:
            count = rag.add_document(f.name, f.getvalue())
            if count:
                st.success(f"{f.name}: {count} parts added")
            else:
                st.warning(f"{f.name}: no readable text (scanned PDF?)")
    if st.button("Clear chat"):
        memory.clear_chat()
        st.rerun()
    if chat := memory.history(limit=1000):
        st.download_button("⬇️ Download chat", file_name="chitthi-chat.txt",
                           data="\n\n".join(f"{m['role']}: {m['content']}" for m in chat))

past_messages = memory.history(limit=50)
header(compact=bool(past_messages))

buddy = st.empty()  # the movable robot and widgets
with buddy:
    widgets(mood_for(past_messages[-1]["content"]) if past_messages else "happy", widgets_on)


def bubble(role: str, number: int):
    """A chat message inside a named box, so CSS can place it left or right."""
    return st.container(key=f"msg-{role}-{number}").chat_message(role, avatar=AVATARS[role])


for number, message in enumerate(past_messages):
    bubble(message["role"], number).markdown(message["content"])

# Topic cards, shown in an empty chat
suggestion = None
topics = {"🔭 Space": "Explain black holes simply", "🧬 Science": "How does DNA work?",
          "🏛️ History": "Tell me about the Indus Valley Civilisation",
          "💻 Technology": "What is agentic AI?", "🍲 Food": "Teach me an easy paneer recipe",
          "🎨 Art": "Tell me about Madhubani painting"}
if not past_messages:
    grid = st.columns(3)
    for number, (label, prompt) in enumerate(topics.items()):
        if grid[number % 3].button(label, key=f"topic-{number}", width="stretch"):
            suggestion = prompt

# Quick buttons
ideas = {"😂 Joke": "Tell me a clean, funny joke", "📖 Story": "Tell me a short sweet story",
         "🧠 Quiz": "Ask me one fun quiz question and wait for my answer",
         "🌤️ Weather": "What is the weather in Delhi?", "📰 News": "Search today's top AI news"}
for column, (label, prompt) in zip(st.columns(len(ideas)), ideas.items()):
    if column.button(label):
        suggestion = prompt

sent = st.chat_input("Ask Chitthi, or tap the mic", accept_audio=True)
question = suggestion
if sent:
    question = sent.text
    if sent.audio:
        try:
            with st.spinner("Listening..."):
                question = f"{sent.text} {transcribe(sent.audio.getvalue())}".strip()
        except RuntimeError as error:
            st.error(str(error))
            with buddy:
                widgets("sad", widgets_on)
            st.stop()

if question:
    bubble("user", len(past_messages)).markdown(question)
    past = memory.history()
    with buddy:
        widgets("thinking", widgets_on)
    called, request = strip_wake_word(question)
    with bubble("assistant", len(past_messages) + 1):
        try:
            box = st.container()
            live = st.empty()  # the answer appears here as it is written
            with box.status("Working...") as status:
                if called and not request:
                    answer = GREETING  # only the name was said
                elif mode == "Deep research":
                    answer = research(request, on_step=status.write)
                else:
                    answer, used = run_agent(
                        request, past, language=language, on_text=lambda text: live.markdown(text + " ▌"),
                        on_tool=lambda n, a, r: status.write(f"🔧 {n} {a}"))
                    status.write(f"Answered by {used}")
                status.update(label="Done", state="complete")
            live.markdown(answer)
            if voice_on and (audio := speak(answer, voice_style, language)):
                st.audio(audio, format="audio/mp3", autoplay=True)
            memory.add_message("user", question)
            memory.add_message("assistant", answer)
            with buddy:
                widgets(mood_for(f"{question} {answer}"), widgets_on)
        except RuntimeError as error:
            st.error(str(error))
            with buddy:
                widgets("sad", widgets_on)
