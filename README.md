# AI Study Buddy

A responsive personal study workspace with an optional AI tutor, notes, study tasks, flashcards, quiz tracking and a progress dashboard. Built with Python's standard library, SQLite, HTML, CSS and vanilla JavaScript.

## Features
- **AI Tutor:** Ask study questions. Configure an OpenAI-compatible chat-completions endpoint to enable generated explanations. Without a key, the app explains how to enable AI mode.
- **Notes:** Create, browse and delete persistent notes.
- **Planner:** Add dated tasks, mark them complete and remove them.
- **Flashcards:** Create question/answer cards and reveal answers for active recall.
- **Quiz tracker:** Record scores from 0 to 100 and see your average.
- **Dashboard:** Live counts for notes, tasks, completion, cards and quiz scores.
- SQLite persistence; no frontend build step or third-party Python package required.

## Requirements
- Python 3.10+
- A modern browser
- Optional: API key for an OpenAI-compatible chat-completions service

## Run locally
```bash
git clone https://github.com/ayushxdev00/AI-Study-Buddy.git
cd AI-Study-Buddy
python app.py
``
Open http://localhost:8000.

## Enable AI tutor
Set environment variables before starting the server:
```bash
export OPENAI_API_KEY="your-key"
export OPENAI_MODEL="gpt-4o-mini"
# Optional for a compatible provider:
export OPENAI_BASE_URL="https://api.openai.com/v1"
python app.py
``
Never commit API keys. The server reads the key from its environment and makes the provider request server-side.

## Configuration
- `PORT`: server port (default `8000`)
- `STUDY_BUDDY_DB`: SQLite file path (default `study_buddy.db`)
- `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_BASE_URL`: optional AI tutor settings

## Tests
Run from the repository root:
```bash
python -m unittest discover -s tests -v
``

## API overview
- `GET /api/health`, `GET /api/stats`
- `GET|POST /api/notes`, `DELETE /api/notes/{id}`
- `GET|POST /api/tasks`, `PATCH /api/tasks/{id}`, `DELETE /api/tasks/{id}`
- `GET|POST /api/cards`, `DELETE /api/cards/{id}`
- `GET|POST /api/scores`, `DELETE /api/scores/{id}`
- `POST /api/tutor`

## Deployment note
This app is a long-running Python HTTP server with a local SQLite database. Deploy it to a Python-capable host that supports persistent disk storage. Vercel's standard serverless functions are not a drop-in host for this single-process SQLite server; deployment there would require adapting the backend to serverless functions and a managed database.

## Security and limitations
This is a learning project, not a multi-user production service. Add authentication, request rate limits, CSRF protection and stronger operational controls before exposing it publicly. Do not use a personal API key on an untrusted shared server.
