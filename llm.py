"""One interface for several free LLM providers, with automatic fallback.

All of them speak the OpenAI API format, so one library covers everything.
"""
from dataclasses import dataclass

from openai import OpenAI, OpenAIError
from openai.types.chat import ChatCompletionMessage

from .config import env

SPECS = {
    "gemini": ("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/",
               "GEMINI_MODEL", "gemini-3.5-flash-lite"),
    "groq": ("GROQ_API_KEY", "https://api.groq.com/openai/v1",
             "GROQ_MODEL", "openai/gpt-oss-120b"),
    "openrouter": ("OPENROUTER_API_KEY", "https://openrouter.ai/api/v1",
                   "OPENROUTER_MODEL", "openrouter/free"),
    "ollama": (None, "http://localhost:11434/v1", "OLLAMA_MODEL", ""),
}


@dataclass
class Provider:
    name: str
    model: str
    client: OpenAI

    def chat(self, messages: list, tools: list | None = None, on_text=None):
        extra = {"tools": tools} if tools else {}
        if self.name == "ollama":
            # "Thinking" is very slow on ordinary laptops, so switch it off
            extra["reasoning_effort"] = env("OLLAMA_THINKING", "none")
        if on_text:
            return self.stream(messages, extra, on_text)
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, **extra)
        if not response.choices:
            raise OpenAIError("The provider returned no answer.")
        return response.choices[0].message

    def stream(self, messages: list, extra: dict, on_text):
        """Show the answer while it is written, and collect any tool calls."""
        text, calls = "", []
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, stream=True, **extra)
        for chunk in response:
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta.content:
                text += delta.content
                on_text(text)
            for part in delta.tool_calls or []:
                data = part.model_dump(exclude_none=True)
                index, function = data.pop("index", None), data.pop("function", {})
                call = next((c for c in calls if c["index"] == index), None)
                # some providers reuse the index, so a new id also means a new call
                if call is None or (data.get("id") and call.get("id") not in (None, data["id"])):
                    call = {"index": index, "type": "function",
                            "function": {"name": "", "arguments": ""}}
                    calls.append(call)
                call.update(data)  # keeps extras such as Gemini's thought signature
                call["function"]["name"] = function.get("name") or call["function"]["name"]
                call["function"]["arguments"] += function.get("arguments") or ""
        for number, call in enumerate(calls):
            call.pop("index")
            call.setdefault("id", f"call_{number}")
        return ChatCompletionMessage.model_validate(
            {"role": "assistant", "content": text or None, "tool_calls": calls or None})


def providers() -> list[Provider]:
    found = []
    for name in env("PROVIDER_ORDER", "gemini,groq,openrouter,ollama").split(","):
        name = name.strip().lower()
        if name not in SPECS:
            continue
        key_var, url, model_var, default = SPECS[name]
        key = env(key_var) if key_var else "ollama"
        model = env(model_var, default)
        if key and model:
            wait = 300 if name == "ollama" else 60  # local models are slower
            client = OpenAI(api_key=key, base_url=url, timeout=wait, max_retries=1)
            found.append(Provider(name, model, client))
    return found


def with_fallback(task):
    """Run task(provider) on each provider until one succeeds."""
    available = providers()
    if not available:
        raise RuntimeError("No API key found. Copy .env.example to .env and add a key.")
    errors = []
    for provider in available:
        try:
            return task(provider), provider.name
        except OpenAIError as error:
            errors.append(f"{provider.name} ({provider.model}): {error}")
    raise RuntimeError("All providers failed:\n" + "\n".join(errors))


def ask(system: str, user: str) -> str:
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    answer, _ = with_fallback(lambda p: p.chat(messages).content or "")
    return answer
