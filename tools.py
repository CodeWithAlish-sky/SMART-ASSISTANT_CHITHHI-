"""Tools the agent can call. Add your own: write a function, then register it in TOOLS."""
import ast
import json
import operator
from datetime import datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from . import memory, rag

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
       ast.Mod: operator.mod, ast.Pow: operator.pow, ast.USub: operator.neg}


def calculator(expression: str) -> str:
    """Calculate a math expression such as (12+3)*4/5."""
    def solve(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
            return OPS[type(node.op)](solve(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in OPS:
            left, right = solve(node.left), solve(node.right)
            if isinstance(node.op, ast.Pow) and (abs(left) > 1e6 or abs(right) > 100):
                raise ValueError("power is too large")
            return OPS[type(node.op)](left, right)
        raise ValueError("only numbers and + - * / // % ** are allowed")

    if len(expression) > 200:
        raise ValueError("expression is too long")
    return str(solve(ast.parse(expression, mode="eval").body))


def current_time() -> str:
    """Get the current date and time of this computer."""
    return datetime.now().astimezone().strftime("%A, %d %B %Y, %H:%M %Z")


def web_search(query: str) -> str:
    """Search the web for recent information."""
    from ddgs import DDGS
    results = DDGS().text(query, max_results=4)
    return "\n\n".join(f"{r['title']}\n{r['href']}\n{r['body']}" for r in results) or "No results."


def search_documents(query: str) -> str:
    """Search the files the user uploaded."""
    hits = rag.search(query)
    return "\n\n".join(f"[{source}] {text}" for source, text in hits) or "Nothing found."


def save_note(text: str) -> str:
    """Remember a fact for future chats, only when the user asks."""
    memory.save_note(text)
    return "Saved."


def read_notes() -> str:
    """Read everything the user asked you to remember."""
    return "\n".join(memory.all_notes()) or "No notes yet."


def get_json(url: str, **params) -> dict:
    request = Request(f"{url}?{urlencode(params)}",
                      headers={"User-Agent": "Chitthi-Assistant/1.0 (learning project)"})
    with urlopen(request, timeout=15) as response:
        return json.load(response)


def weather(city: str) -> str:
    """Get the current weather of a city."""
    found = get_json("https://geocoding-api.open-meteo.com/v1/search", name=city, count=1)
    if not found.get("results"):
        return "City not found."
    place = found["results"][0]
    now = get_json("https://api.open-meteo.com/v1/forecast",
                   latitude=place["latitude"], longitude=place["longitude"],
                   current="temperature_2m,relative_humidity_2m,wind_speed_10m")["current"]
    return (f"{place['name']}: {now['temperature_2m']} C, humidity "
            f"{now['relative_humidity_2m']}%, wind {now['wind_speed_10m']} km/h (Open-Meteo)")


def wikipedia(topic: str) -> str:
    """Look up encyclopedia facts on any subject: science, history, people, places."""
    language = "hi" if any("\u0900" <= ch <= "\u097f" for ch in topic) else "en"
    data = get_json(f"https://{language}.wikipedia.org/w/api.php", action="query", format="json",
                    generator="search", gsrsearch=topic, gsrlimit=2, prop="extracts",
                    exintro=1, explaintext=1, exlimit=2)
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p["index"])
    return "\n\n".join(
        f"{p['title']} (https://{language}.wikipedia.org/?curid={p['pageid']})\n{p['extract'][:1300]}"
        for p in pages) or "No article found."


def add_task(task: str) -> str:
    """Add a task to the user's to-do list."""
    memory.add_task(task)
    return "Task added."


def list_tasks() -> str:
    """Show the pending tasks in the to-do list."""
    return "\n".join(memory.open_tasks()) or "No pending tasks."


def complete_task(task: str) -> str:
    """Mark a task as done. Use the exact task text."""
    return "Done." if memory.finish_task(task) else "Task not found."


TOOLS = {f.__name__: f for f in
         (calculator, current_time, web_search, search_documents, save_note, read_notes,
          weather, wikipedia, add_task, list_tasks, complete_task)}


def schema(func) -> dict:
    params = [n for n in func.__annotations__ if n != "return"]
    return {"type": "function", "function": {
        "name": func.__name__,
        "description": func.__doc__,
        "parameters": {"type": "object",
                       "properties": {p: {"type": "string"} for p in params},
                       "required": params}}}


SCHEMAS = [schema(f) for f in TOOLS.values()]


def run_tool(name: str, args: dict) -> str:
    """Errors are returned as text so the model can correct itself."""
    try:
        return str(TOOLS[name](**args))[:3000]  # keep within free token limits
    except Exception as error:
        return f"Tool error: {type(error).__name__}: {error}"
