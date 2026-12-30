"""Offline tests: no API key or internet needed."""
from types import SimpleNamespace

import pytest
from openai import OpenAIError
from openai.types.chat import ChatCompletionChunk, ChatCompletionMessage

from assistant import agent, llm, memory, rag, tools, ui, voice


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("GEMINI_API_KEY", "")


def test_calculator():
    assert tools.calculator("(2+3)*4") == "20"
    assert tools.run_tool("calculator", {"expression": "__import__('os')"}).startswith("Tool error")
    assert tools.run_tool("calculator", {"expression": "9**9**9"}).startswith("Tool error")


def test_memory():
    memory.add_message("user", "hi")
    memory.save_note("I like Python")
    memory.save_note("I like Python")
    assert memory.history() == [{"role": "user", "content": "hi"}]
    assert memory.all_notes() == ["I like Python"]


def test_documents():
    assert rag.add_document("a.txt", b"The warranty lasts two years.") == 1
    rag.add_document("b.txt", b"Bananas are yellow.")
    assert rag.search("how long is the warranty")[0][0] == "a.txt"


class Fake:
    def __init__(self, name, replies):
        self.name, self.model, self.replies = name, "fake", replies

    def chat(self, messages, tools=None, on_text=None):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return ChatCompletionMessage.model_validate(reply)


def test_agent_uses_tool_and_falls_back(monkeypatch):
    call = {"role": "assistant", "tool_calls": [{"id": "1", "type": "function",
            "function": {"name": "calculator", "arguments": '{"expression": "6*7"}'}}]}
    broken = Fake("first", [OpenAIError("limit reached")])
    working = Fake("second", [call, {"role": "assistant", "content": "42"}])
    monkeypatch.setattr(llm, "providers", lambda: [broken, working])
    used = []
    answer = agent.run_agent("6 times 7?", [], on_tool=lambda n, a, r: used.append(r))
    assert answer == ("42", "second")
    assert used == ["42"]


def test_streaming_joins_text_and_tool_calls():
    def chunk(**delta):
        return ChatCompletionChunk.model_validate({"id": "x", "object": "chat.completion.chunk",
            "created": 0, "model": "fake", "choices": [{"index": 0, "delta": delta}]})

    parts = [chunk(content="Hel"), chunk(content="lo"),
             chunk(tool_calls=[{"index": 0, "id": "a", "extra_content": {"sig": "s"},
                                "function": {"name": "calculator", "arguments": '{"expres'}}]),
             chunk(tool_calls=[{"index": 0, "function": {"arguments": 'sion": "1+1"}'}}])]
    completions = SimpleNamespace(create=lambda **kwargs: parts)
    client = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    seen = []
    reply = llm.Provider("gemini", "fake", client).chat([], on_text=seen.append)
    assert seen == ["Hel", "Hello"]
    call = reply.tool_calls[0].model_dump()
    assert call["function"] == {"name": "calculator", "arguments": '{"expression": "1+1"}'}
    assert call["extra_content"] == {"sig": "s"}


@pytest.mark.parametrize("said, expected", [
    ("Hey Chitthi: what is AI?", (True, "what is AI?")),
    ("hello chitti", (True, "")),
    ("चिट्ठी, आज क्या तारीख है", (True, "आज क्या तारीख है")),
    ("chittiness is a word", (False, "chittiness is a word")),
    ("what is a chitthi", (False, "what is a chitthi")),
])
def test_wake_word(said, expected):
    assert voice.strip_wake_word(said) == expected


def test_speech_text_is_cleaned():
    assert voice.clean_for_speech("**Hi** [site](https://a.b) ```x=1```") == "Hi site"


def test_tasks_and_weather(monkeypatch):
    tools.run_tool("add_task", {"task": "study"})
    assert tools.list_tasks() == "study"
    assert tools.run_tool("complete_task", {"task": "study"}) == "Done."
    replies = [{"results": [{"name": "Delhi", "latitude": 1, "longitude": 2}]},
               {"current": {"temperature_2m": 20, "relative_humidity_2m": 50, "wind_speed_10m": 5}}]
    monkeypatch.setattr(tools, "get_json", lambda url, **params: replies.pop(0))
    assert tools.weather("Delhi").startswith("Delhi: 20 C")


def test_mood():
    assert ui.mood_for("Thank you Chitthi") == "love"
    assert ui.mood_for("2 + 2 = 4") == "happy"


def test_backup_voice(monkeypatch):
    def broken(*args):
        raise OSError("offline")

    monkeypatch.setattr(voice, "neural_voice", broken)
    monkeypatch.setattr(voice, "google_voice", lambda text: b"mp3")
    assert voice.speak("hello") == b"mp3"


def test_wikipedia(monkeypatch):
    page = {"index": 1, "pageid": 7, "title": "Moon", "extract": "The Moon orbits Earth."}
    monkeypatch.setattr(tools, "get_json", lambda url, **p: {"query": {"pages": {"7": page}}})
    assert "curid=7" in tools.wikipedia("moon")
    monkeypatch.setattr(tools, "get_json", lambda url, **p: {})
    assert tools.wikipedia("zzzz") == "No article found."
    assert ui.mood_for("Oops, mujhe pakka nahi pata") == "sad"
