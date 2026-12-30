"""Look of the app: purple, black and white, chat bubbles and movable widgets."""
import base64
import json
import re

import streamlit as st

from .config import ROOT

BOT = str(ROOT / "assets" / "robot.svg")
AVATARS = {"assistant": BOT, "user": "🧑"}

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@400;600;700&display=swap');
.stApp {background: radial-gradient(circle at 50% -10%, #3B1578 0%, #0E0820 45%, #050308 100%);}
.stApp, .stApp p, .stApp li, .stApp label, .stApp textarea, .stApp input, .stApp h1,
.stApp h2, .stApp h3 {font-family: 'Baloo 2', sans-serif; color: #FFFFFF;}
.stApp p, .stApp li, .stApp textarea {font-size: 1.12rem;}
header[data-testid="stHeader"], [data-testid="stBottom"] > div {background: transparent;}
section[data-testid="stSidebar"] {background: #0D0819; border-right: 1px solid #4C2A85;}
.hero {text-align: center; margin-bottom: 1rem;}
.hero img {width: 140px; filter: drop-shadow(0 0 28px #8B5CF6);}
.hero.small img {width: 64px;}
.hero h1 {font-size: 2.4rem; padding: .2rem 0 0;}
.hero p {color: #C4B5FD;}
/* your messages sit on the right, Chitthi's on the left */
[class*="st-key-msg-user"] [data-testid="stChatMessage"] {flex-direction: row-reverse;
  width: fit-content; max-width: 80%; margin-left: auto; padding: .7rem 1rem;
  background: linear-gradient(135deg, #7C3AED, #4C1D95); border-radius: 22px 22px 4px 22px;}
[class*="st-key-msg-assistant"] [data-testid="stChatMessage"] {background: #170F2B;
  border: 1px solid #4C2A85; border-radius: 22px 22px 22px 4px; padding: 1rem;}
[data-testid="stChatInput"] > div {background: #120B23; border: 1px solid #8B5CF6;
  box-shadow: 0 0 18px rgba(139, 92, 246, .35);}
[data-testid="stChatInput"] textarea::placeholder {color: #C4B5FD;}
.stButton button, .stDownloadButton button {background: linear-gradient(135deg, #7C3AED, #4C1D95);
  color: #FFFFFF; border: 1px solid #A78BFA; width: 100%; border-radius: 999px;}
.stButton button:hover {box-shadow: 0 0 16px #8B5CF6; color: #FFFFFF; border-color: #FFFFFF;}
/* galaxy: twinkling stars, glass panels, shimmering title */
.stApp::before {content: ""; position: fixed; inset: 0; pointer-events: none;
  background-image: radial-gradient(1.5px 1.5px at 20px 30px, #fff, transparent),
    radial-gradient(1px 1px at 90px 120px, #C4B5FD, transparent),
    radial-gradient(2px 2px at 160px 60px, #F9A8D4, transparent),
    radial-gradient(1px 1px at 200px 180px, #fff, transparent);
  background-size: 230px 230px; animation: twinkle 4s ease-in-out infinite alternate;}
@keyframes twinkle {from {opacity: .15;} to {opacity: .6;}}
.hero h1 .glow {background: linear-gradient(90deg, #C4B5FD, #F9A8D4, #FFFFFF, #8B5CF6, #C4B5FD);
  background-size: 300% 100%; -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; animation: shimmer 7s linear infinite;}
@keyframes shimmer {to {background-position: 300% 0;}}
[class*="st-key-msg-"] {animation: rise .4s ease-out;}
@keyframes rise {from {opacity: 0; transform: translateY(12px);}}
[class*="st-key-msg-assistant"] [data-testid="stChatMessage"] {backdrop-filter: blur(10px);
  background: rgba(35, 21, 66, .7); box-shadow: 0 8px 28px rgba(0, 0, 0, .35);}
[class*="st-key-topic"] button {min-height: 5.2rem; border-radius: 20px;
  background: rgba(76, 29, 149, .35); backdrop-filter: blur(8px); transition: transform .2s;}
[class*="st-key-topic"] button:hover {transform: translateY(-5px) scale(1.03);}
@media (prefers-reduced-motion: reduce) {.stApp::before, .hero h1 .glow, [class*="st-key-"] {animation: none;}}
</style>"""

MOODS = (("love", r"\b(love|thank|thanks|shukriya|dhanyavad|pyaar)\b|धन्यवाद|प्यार"),
         ("sad", r"\b(oops|sorry|sad|error|unfortunately|dukh|udaas)\b|nahi pata|माफ़|दुख"),
         ("excited", r"\b(congrats|congratulations|yay|great|awesome|badhai|party)\b|बधाई"),
         ("surprised", r"\b(wow|amazing|surprising|waah)\b|वाह"))


def mood_for(text: str) -> str:
    """Pick the robot's emotion from the words in a chat turn."""
    for mood, pattern in MOODS:
        if re.search(pattern, text, re.IGNORECASE):
            return mood
    return "happy"


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def widgets(mood: str, visible: bool) -> None:
    code = (ROOT / "assets" / "widgets.js").read_text(encoding="utf-8")
    code += f"\nwindow.chitthiWidgets.set({json.dumps(mood)}, {json.dumps(visible)});"
    # Streamlit strips scripts that contain HTML tags, so the code is sent encoded
    packed = base64.b64encode(code.encode()).decode()
    st.html(f'<script>(0, eval)(new TextDecoder().decode('
            f'Uint8Array.from(atob("{packed}"), c => c.charCodeAt(0))));</script>',
            unsafe_allow_javascript=True)


def header(compact: bool = False) -> None:
    image = base64.b64encode((ROOT / "assets" / "robot.svg").read_bytes()).decode()
    size = "hero small" if compact else "hero"
    st.markdown(
        f'<div class="{size}"><img src="data:image/svg+xml;base64,{image}" alt="Robot">'
        "<h1><span class=\"glow\">Chitthi</span> 💌</h1><p>Ask me about anything in the universe ✨ "
        "or say &quot;Hey Chitthi&quot;</p></div>",
        unsafe_allow_html=True)
