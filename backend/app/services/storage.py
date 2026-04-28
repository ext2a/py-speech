import boto3
from app.core.config import get_settings

MAX_BYTES = 16000 * 2 * 60 * 5  # 5 minutes


class AudioStorage:
    def __init__(self) -> None:
        self._buffers: dict[str, bytearray] = {}

    def append(self, call_sid: str, pcm16_16khz: bytes) -> None:
        buf = self._buffers.setdefault(call_sid, bytearray())
        buf.extend(pcm16_16khz)

        if len(buf) > MAX_BYTES:
            del buf[: len(buf) - MAX_BYTES]

    def get(self, call_sid: str) -> bytes:
        return bytes(self._buffers.get(call_sid, b""))

    def clear(self, call_sid: str) -> None:
        self._buffers.pop(call_sid, None)

    def upload_raw_audio(self, call_sid: str) -> str | None:
        settings = get_settings()
        audio = self.get(call_sid)

        if not audio or not settings.s3_bucket:
            return None

        try:
            client = boto3.client(
                "s3",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )

            key = f"calls/{call_sid}/audio.pcm"

            client.put_object(
                Bucket=settings.s3_bucket,
                Key=key,
                Body=audio,
                ContentType="audio/L16",
            )

            self.clear(call_sid)

            return f"s3://{settings.s3_bucket}/{key}"

        except Exception:
            return None


audio_storage = AudioStorage()