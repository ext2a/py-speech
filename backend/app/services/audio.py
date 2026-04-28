import sys
from array import array


def _ulaw_to_pcm16(payload: bytes) -> bytes:
    samples = array("h")
    for value in payload:
        decoded = _decode_ulaw_sample(value)
        samples.append(decoded)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples.tobytes()


def _decode_ulaw_sample(value: int) -> int:
    value = ~value & 0xFF
    sign = value & 0x80
    exponent = (value >> 4) & 0x07
    mantissa = value & 0x0F
    sample = ((mantissa << 3) + 0x84) << exponent
    sample -= 0x84
    return -sample if sign else sample


def _resample_8khz_to_16khz(pcm_8khz: bytes) -> bytes:
    samples = array("h")
    samples.frombytes(pcm_8khz)
    if sys.byteorder != "little":
        samples.byteswap()

    upsampled = array("h")
    for index, sample in enumerate(samples):
        next_sample = samples[index + 1] if index + 1 < len(samples) else sample
        upsampled.append(sample)
        upsampled.append(int((sample + next_sample) / 2))

    if sys.byteorder != "little":
        upsampled.byteswap()
    return upsampled.tobytes()


def mulaw_8khz_to_pcm16_16khz(payload: bytes) -> bytes:
    """Convert Twilio mulaw 8kHz mono audio to signed 16-bit PCM 16kHz mono."""
    try:
        import audioop

        pcm_8khz = audioop.ulaw2lin(payload, 2)
        pcm_16khz, _ = audioop.ratecv(pcm_8khz, 2, 1, 8000, 16000, None)
        return pcm_16khz
    except ModuleNotFoundError:
        return _resample_8khz_to_16khz(_ulaw_to_pcm16(payload))


def pcm_duration_ms(pcm_bytes: bytes) -> int:
    samples = len(pcm_bytes) // 2
    return int(samples / 16000 * 1000)
