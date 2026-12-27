# Orbit · Personal AI workspace

Orbit combines chat, a persistent memory, a task list and searchable notes in a single local dashboard. Use it as a personal assistant on your computer. The app runs on top of macOS, Linux or Windows.

## First launch on macOS

1. Unzip the project. Open the **Orbit** folder in VS Code. You should see `app.py` in the Explorer.
2. Select **Terminal → New Terminal**. Use Python 3.10 or later.
3. Run `python3 app.py`. The app opens at http://127.0.0.1:8765/ in your default browser. If the tab doesn't appear, enter that address manually.
4. Keep that terminal open while using Orbit. Press Control+C to stop the server. Use the same command to restart.

The existing app requires no pip install, API key, database service or Node.js runtime. To use or test the experimental Phase 2 tool layer, install its dependency with `python3 -m pip install -r requirements.txt`. If port 8765 is already occupied, use `ORBIT_PORT=8877 python3 app.py`.

## Try a two-minute workflow

Send each of the following messages separately. Press Enter to send and Shift+Enter for another line.

- `Remember that I prefer evening study sessions`
- `Task: Review gradient descent today`
- `Task: Write a short summary tomorrow`
- `Note: Compare SGD with Adam using one experiment`
- `Plan my day`
- `Search for Adam`
- `What do you remember about me?`

The planner selects up to three unfinished tasks, starting with overdue and current tasks, then undated tasks. It suggests 25-minute blocks. Dates can be today, tomorrow or a final YYYY-MM-DD. Due dates don't generate notifications. Use the check circle to finish a task or click its text to edit it. Use the question mark for help.

## Enable AI chat

Install [Ollama for Mac](https://ollama.com/download/mac) and open it. In a **second** terminal run:

```sh
ollama pull qwen2.5:1.5b
```

Open Orbit settings via the gear. Refresh models, select the downloaded model, then save. You can also choose another installed text chat model. Try asking “How can I study the topics in my notes in 40 minutes using my preferences?”

If you see only Local commands, check `ollama list` in Terminal and make sure Ollama is running on its default port, 11434. Initial responses can take longer while a model loads. Small models can make mistakes. Switch back to Local commands at any time.

## How it works

- `app.py` serves a browser interface and a JSON API on the loopback address. SQLite creates the tables on launch.
- `assistant.py` handles explicit English commands first, so basic actions work offline. For other questions it sends selected saved context and recent conversation to the chosen local Ollama endpoint. Retrieval ranks items by shared words, giving memories priority on ties. The model sees only a subset of your data.
- `ui/app.js` handles views and forms. The background illustration is drawn by `ui/orb.js`.
- `python3 -m unittest -v` runs the automated tests in disposable databases after installing `requirements.txt`. Model tests use simulated responses.

## Data and limits

Your display name starts as Abhijeet. Change it in Settings. Data is saved in `~/.orbit-personal/workspace.sqlite` outside the project. Stop Orbit before copying the file for backup. To start a separate workspace, launch with `ORBIT_HOME="$HOME/.orbit-second" python3 app.py`.

The database is unencrypted. Use a private computer and keep secrets out of chat. The app has no user authentication and is intended only for local use. Do not expose it on a network. Use a local model for private data. The app filters known Ollama cloud entries. Your Ollama installation controls model execution.

The chat displays the most recent 100 messages. Deleting a saved item does not remove copies in chat. Clear history separately in Chat. Model replies only produce text. They cannot execute commands. This version has no email, calendar, voice, filesystem automation or background agent access.
# Orbit
