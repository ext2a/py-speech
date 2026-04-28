# Real-Time Japanese to English Call Assistant

Production-oriented scaffold for live Twilio phone call ingestion, Japanese speech transcription, English translation, speaker labeling, live summaries, final summaries, and export.

The backend runs without external credentials in mock mode so the UI and pipeline can be exercised locally. Set provider environment variables to enable Twilio, OpenAI, local Whisper, pyannote, PostgreSQL, and S3 integrations.

## Architecture

- `backend/`: FastAPI app with Twilio webhook endpoints, Twilio Media Streams WebSocket, call pipeline orchestration, provider abstractions, persistence, and exports.
- `frontend/`: React 18 + Tailwind UI for live transcript, live summary, final summary modal, and JSON export.
- `db/schema.sql`: PostgreSQL schema for calls, transcript segments, summaries, audio recordings, and settings.
- `infra/docker-compose.yml`: Local Postgres and MinIO-compatible object storage for development.
- `docs/deployment.md`: AWS deployment checklist.

## Quick Start

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Optional GPU speech and diarization dependencies:

```powershell
pip install -r requirements-gpu.txt
```

Frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Key Environment Variables

Copy `.env.example` and set only what you need:

- `PUBLIC_BASE_URL`: HTTPS base URL used by Twilio webhooks.
- `OPENAI_API_KEY`: Enables real translation and summarization.
- `TRANSLATION_MODEL`: Defaults to `gpt-4o` because the specification requested GPT-4o.
- `SUMMARY_MODEL`: Defaults to `gpt-4o`.
- `STT_PROVIDER`: `mock`, `local_whisper`, or `openai`.
- `WHISPER_MODEL`: Defaults to `large-v3` for local Whisper.
- `DIARIZATION_PROVIDER`: `mock` or `pyannote`.
- `PYANNOTE_AUTH_TOKEN`: Required for pyannote pipelines.
- `DATABASE_URL`: PostgreSQL connection string.
- `S3_BUCKET`, `AWS_REGION`, `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`: Enables raw audio upload.

## Twilio Flow

1. Configure a Twilio number voice webhook to `POST /api/twilio/voice`.
2. The backend returns TwiML with `<Connect><Stream url="wss://.../api/twilio/media/{call_sid}" /></Connect>`.
3. Twilio streams mulaw 8kHz mono payloads.
4. Backend converts chunks to PCM 16kHz, windows audio, transcribes Japanese, labels speakers, translates sentences, and broadcasts updates to browser clients.
5. Configure call status callback to `POST /api/twilio/status`; `completed` triggers final summary and storage.

## Current Scope

This is a production scaffold, not a full deployment. The code includes real interfaces for Twilio, OpenAI, local Whisper, pyannote, Postgres, S3, and PDF/JSON export, with mock fallbacks to support local development before GPU and cloud credentials are available.
