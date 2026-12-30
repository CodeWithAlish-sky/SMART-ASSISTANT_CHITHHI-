"""Voice: speech to text (Groq Whisper), text to speech (gTTS) and the "Hey Chitthi" greeting."""
import io
import re

from openai import OpenAI, OpenAIError

from .config import env
from .llm import SPECS

NAME = "Chitthi"
GREETING = "Namaste! Main Chitthi hoon. Boliye, main aapki kya madad karun?"
WAKE = re.compile(
    r"^\s*(?:(?:hey|hi|hello|ok|okay|namaste|हे|हेलो|नमस्ते)[\s,!.]+)?"
    r"(?:ch?it+h?i|चिट्ठी|चिठ्ठी|चिट्टी|चिठी)(?=$|[\s,!.?:।-])[\s,!.?:।-]*",
    re.IGNORECASE)


def strip_wake_word(text: str) -> tuple[bool, str]:
    """Return (was Chitthi called?, the rest of the message)."""
    match = WAKE.match(text)
    return (True, text[match.end():].strip()) if match else (False, text.strip())


def transcribe(audio: bytes) -> str:
    key = env("GROQ_API_KEY")
    if not key:
        raise RuntimeError("Voice input needs GROQ_API_KEY in .env")
    client = OpenAI(api_key=key, base_url=SPECS["groq"][1], timeout=60)
    try:
        result = client.audio.transcriptions.create(
            model=env("GROQ_STT_MODEL", "whisper-large-v3-turbo"),
            file=("voice.wav", audio),
            prompt="Hey Chitthi. The speaker uses English, Hindi or Hinglish.")
    except OpenAIError as error:
        raise RuntimeError(f"Could not understand the audio: {error}") from error
    return result.text.strip()


def clean_for_speech(text: str) -> str:
    """Drop code, links and symbols that sound bad when read aloud."""
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+|[*_#`|>]", " ", text)
    return re.sub(r"\s+", " ", text).strip()[:600]


def neural_voice(text: str, style: str, language: str) -> bytes:
    """Microsoft Edge voices through edge-tts (free and unofficial)."""
    import edge_tts

    child = style == "Cute child"
    if re.search(r"[\u0900-\u097F]", text):
        voice, pitch = "hi-IN-SwaraNeural", "+40Hz"
    elif language == "English" and child:
        voice, pitch = "en-US-AnaNeural", "+10Hz"  # a real child-style voice
    else:
        voice, pitch = "en-IN-NeerjaNeural", "+40Hz"
    talk = edge_tts.Communicate(text, voice, pitch=pitch if child else "+0Hz",
                                connect_timeout=8, receive_timeout=20)
    return b"".join(c["data"] for c in talk.stream_sync() if c["type"] == "audio")


def google_voice(text: str) -> bytes:
    """Backup voice (adult)."""
    from gtts import gTTS

    hindi = re.search(r"[\u0900-\u097F]", text)
    buffer = io.BytesIO()
    gTTS(text, lang="hi" if hindi else "en", tld="co.in").write_to_fp(buffer)
    return buffer.getvalue()


def speak(text: str, style: str = "Cute child", language: str = "Auto") -> bytes | None:
    """Return MP3 audio, or None when speech is not possible."""
    text = clean_for_speech(text)
    if not text:
        return None
    for make in (lambda: neural_voice(text, style, language), lambda: google_voice(text)):
        try:
            if audio := make():
                return audio
        except Exception:  # a voice problem must never break the chat
            pass
    return None
