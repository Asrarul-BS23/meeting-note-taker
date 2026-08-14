# Meeting Note Taker Agent

A self-hosted, LAN-only meeting transcription and summarization app. It captures
both microphone and system (loopback) audio during a meeting, transcribes it
locally with Whisper, optionally identifies speakers, and produces an AI-generated
summary — all without sending audio to a third-party cloud service.

Runs entirely on your own machine/network:
- **Audio capture**: mic (`sounddevice`) + system loopback (`pyaudiowpatch`/WASAPI), mixed locally
- **Transcription**: `faster-whisper` by default (cloud STT providers can be plugged in)
- **Summarization**: local LLM via Ollama, Claude CLI, or a cloud provider via `litellm`
- **Storage**: MSSQL via SQLAlchemy 2.x + Alembic migrations
- **UI**: FastAPI backend + a Tailwind/vanilla-JS frontend served over your LAN

## Prerequisites

- Windows 10/11 (audio capture relies on WASAPI loopback)
- Python 3.11+
- Node.js + npm (for building the frontend)
- SQL Server (local instance or `SQLEXPRESS`), with an ODBC Driver for SQL Server installed
- (Optional) [Ollama](https://ollama.com/) running locally if you want a local LLM for summarization

## Clone

```
git clone https://github.com/Asrarul-BS23/meeting-note-taker.git
cd meeting-note-taker
```

## Backend setup

```
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-dev.txt   # optional, for development/testing
```

Copy the environment template and fill in your values:

```
copy .env.example .env
```

Edit `backend\.env` — at minimum set `DB_SERVER`, `DB_NAME`, and `SECRET_KEY`
(see the comments in `.env.example` for how to generate/find each value).

Create the database (if it doesn't exist yet), then run migrations from the
project root:

```
cd ..
alembic -c backend/alembic.ini upgrade head
```

## Frontend setup

```
cd frontend
npm install
npm run build      # one-off production build
```

Use `npm run dev` instead during active frontend development (watches and
rebuilds CSS/HTML/JS automatically).

## Running the app

From the project root, with the backend venv activated:

```
backend\.venv\Scripts\Activate.ps1
python backend/run.py
```

The app will be available at `http://localhost:8000` (or the `APP_HOST`/`APP_PORT`
you configured in `.env`) to any device on the same LAN.

## Notes

- Never commit `.env`, model weights (`*.pt`), or recorded audio files.
- If the mic sounds too quiet in transcripts, check the `AUDIO_MIC_GAIN` setting
  in `.env` — but fix the root cause (Windows mic input level) first.
