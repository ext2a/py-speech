# AWS Deployment Notes

## Backend

Use an EC2 GPU instance for local Whisper and pyannote. The specification targets an NVIDIA T4 16 GB minimum, so `g4dn.xlarge` is the practical starting point.

Install:

- Python 3.11
- CUDA-compatible NVIDIA driver
- PyTorch build matching the CUDA runtime
- `openai-whisper`
- `pyannote.audio`
- FFmpeg, if you later switch to file-based audio processing

Run FastAPI behind an HTTPS load balancer or reverse proxy that supports WebSocket upgrade. Twilio Media Streams requires a public `wss://` URL.

## Database

Use RDS PostgreSQL and apply `db/schema.sql`. Set `DATABASE_URL` with SSL requirements appropriate to your RDS policy.

## Object Storage

Create an S3 bucket for raw PCM call audio. Set lifecycle policies for retention and compliance. Raw call audio can contain personal data, so restrict bucket access to the backend role.

## Twilio

Configure the number:

- Voice webhook: `POST https://your-domain/api/twilio/voice`
- Status callback: `POST https://your-domain/api/twilio/status`

The backend returns TwiML that opens `<Connect><Stream>` to `/api/twilio/media/{CallSid}`.

## OpenAI

The implementation uses `gpt-4o` for translation and summarization because the project specification requested it. The managed speech-to-text fallback uses `gpt-4o-transcribe`; local production speech-to-text uses Whisper `large-v3` with `language="ja"`.

## Operational Checklist

- Enable structured logs with call SID correlation.
- Add Twilio request signature validation before exposing publicly.
- Add tenant authentication for browser WebSocket clients.
- Add queue/backpressure metrics for active calls.
- Keep live summaries incremental; do not resend full call transcripts every refresh.
- Configure GPU process supervision separately from the API worker if concurrent call volume grows.
