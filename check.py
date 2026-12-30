"""Find out why the assistant is not answering. Run:  python check.py"""
import time

from openai import OpenAIError

from assistant.config import env
from assistant.llm import providers

found = providers()
print("Providers ready:", ", ".join(p.name for p in found) or "NONE")
for name in ("GEMINI", "GROQ", "OPENROUTER"):
    print(f"{name}_API_KEY:", "set" if env(f"{name}_API_KEY") else "empty")

for p in found:
    print(f"\nTesting {p.name} ({p.model}). Please wait...")
    start = time.time()
    try:
        reply = p.chat([{"role": "user", "content": "Reply with the word OK."}])
        print(f"  WORKING in {time.time() - start:.0f} s: {(reply.content or '')[:60]}")
    except OpenAIError as error:
        print(f"  FAILED after {time.time() - start:.0f} s: {str(error)[:300]}")
