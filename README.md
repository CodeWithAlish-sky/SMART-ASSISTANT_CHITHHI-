# GenAI Smart Assistant

An agentic AI assistant built with Python and Streamlit, using free LLM APIs.

**Features:** tool-using agent, web search, document Q&A (RAG), memory, multi-agent
research mode, automatic switching between providers, MCP server, tests, Docker.

## 1. Install the software
- Python 3.15 from https://www.python.org/downloads/ (Windows: tick **Add python.exe to PATH**)
- VS Code from https://code.visualstudio.com, then install the **Python** extension
- Git from https://git-scm.com (needed only for deployment)

## 2. Open the project folder
Unzip the download, then in VS Code: **File > Open Folder > genai-smart-assistant**.
Open a terminal with **Terminal > New Terminal**.

## 3. Create a virtual environment and install packages
Windows (PowerShell):

    py -3.15 -m venv .venv
    .venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

If activation is blocked, run this once, then activate again:

    Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

macOS / Linux:

    python3.15 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

In VS Code press Ctrl+Shift+P, choose **Python: Select Interpreter**, pick `.venv`.

## 4. Get a free API key (one is enough, two or three are better)
| Provider | Where to get the key |
|---|---|
| Google Gemini | https://aistudio.google.com/apikey |
| Groq | https://console.groq.com/keys |
| OpenRouter | https://openrouter.ai/keys |

Copy `.env.example` to a new file named `.env` and paste your key after the `=`.

    copy .env.example .env      (Windows)
    cp .env.example .env        (macOS / Linux)

Gemini also gives better document search. Without it, keyword search is used.

**Privacy:** free tiers may use your prompts to improve their models.
Do not send passwords, ID numbers or confidential documents.

## 5. Run
    streamlit run app.py

The browser opens at http://localhost:8501. You can also press **F5** in VS Code,
or use the terminal version with `python cli.py`.

Try these:
- `What is 18% GST on 45999?`
- `Search the web for the latest Python release`
- `Remember that my project review is on Friday`
- Upload a PDF, click **Add documents**, then ask about it
- Choose **Deep research** and enter a topic

## Voice: talk to Chitthi
- Tap the **mic** in the chat box, say "Hey Chitthi, ...", stop recording and send.
  Allow the microphone when the browser asks. It is not always listening.
- Answers are read aloud (first 600 characters). Turn off with **Speak answers**.
- Speech to text needs `GROQ_API_KEY`: your recording is sent to Groq.
- Text to speech uses gTTS, an unofficial free Google Translate voice: the answer text
  is sent to Google. Turn it off for private documents.

## Widgets, voice and extras
- Drag the robot, clock and focus timer anywhere. Double-click the robot to change its face.
  Switch them off in the sidebar (useful on phones).
- **Voice: Cute child** uses edge-tts, a free unofficial Microsoft voice. If it fails,
  an adult Google voice is used. Spoken text goes to these services.
- Also: to-do list, weather (Open-Meteo), reply language, chat download, quick buttons.

## Knowledge and honesty
Chitthi uses Wikipedia and web search for facts, and is told to admit politely when she
does not know. AI can still be wrong: check important answers.

## 6. Test
    python -m pytest

## 7. Deploy free on Streamlit Community Cloud
1. Create an empty repository on https://github.com (do not add a README there).
2. In the VS Code terminal (replace YOUR_NAME):

       git init
       git add .
       git status

   Check that `.env` is **not** in the list. Then:

       git commit -m "GenAI smart assistant"
       git branch -M main
       git remote add origin https://github.com/YOUR_NAME/genai-smart-assistant.git
       git push -u origin main

3. Go to https://share.streamlit.io, sign in with GitHub, click **Create app**.
4. Choose your repository, branch `main`, main file `app.py`.
5. Open **Advanced settings**. Set Python to **3.15** (if it is not listed, use 3.14).
6. In **Secrets**, paste your keys in this format:

       GEMINI_API_KEY = "your-key"
       GROQ_API_KEY = "your-key"
       APP_PASSWORD = "choose-a-long-password"

7. Click **Deploy**.

**Know before sharing:** everyone who has the password shares one chat history, one set
of notes and documents, and your free quota. It is a personal assistant, not a
multi-user service. Files in the cloud app are temporary and can be lost on restart.

## Project structure
    app.py              web interface
    .streamlit/         theme colours
    assets/robot.svg    robot picture
      (assistant/ui.py  styles)
    cli.py              terminal chat
    mcp_server.py       shares the tools through MCP
    assistant/
      config.py         settings
      llm.py            providers and fallback
      agent.py          agent loop
      tools.py          tools
      rag.py            document search
      memory.py         chat history and notes
      research.py       planner, researcher, writer
    tests/              offline tests

## Add your own tool
In `assistant/tools.py`, write a function and add its name to `TOOLS`:

    def word_count(text: str) -> str:
        """Count the words in a text."""
        return str(len(text.split()))

Parameters must be strings.

## Use the tools from another app (MCP)
In an MCP-compatible app, add a server with command `.venv/Scripts/python`
(macOS/Linux: `.venv/bin/python`) and argument `mcp_server.py`. Use full paths.

## Optional: offline model and Docker
- Install Ollama, download a model that supports tools, and set `OLLAMA_MODEL` in `.env`.
- `docker build -t assistant .` then `docker run -p 8501:8501 --env-file .env assistant`

## Common problems
| Message | Fix |
|---|---|
| No API key found | The file must be named `.env`, not `.env.txt` |
| 429 / rate limit | Wait, or add a second provider key |
| 404 model not found | Model was renamed: update it in `.env` |
| streamlit is not recognized | Activate `.venv` first |
| Web search error | The free search is rate limited; try again later |
