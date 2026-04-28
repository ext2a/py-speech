from app.services.audio import mulaw_8khz_to_pcm16_16khz, pcm_duration_ms


def test_mulaw_to_pcm16_resamples_to_16khz() -> None:
    payload = b"\xff" * 800
    pcm = mulaw_8khz_to_pcm16_16khz(payload)
    assert len(pcm) > len(payload)
    assert 90 <= pcm_duration_ms(pcm) <= 110
