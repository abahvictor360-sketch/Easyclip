from types import SimpleNamespace
from unittest.mock import patch

from src import sound_design


def _config(tmp_path, sounds=("effects", "music"), key="test-key"):
    return SimpleNamespace(
        elevenlabs_api_key=key,
        elevenlabs_sounds=set(sounds),
        audio_library_dir=str(tmp_path),
        freesound_api_key=None,
    )


class _Response:
    status_code = 200
    content = b"ID3fake-mp3"
    text = ""


def test_effect_is_generated_once_and_cached(tmp_path):
    with (
        patch.object(sound_design, "get_config", return_value=_config(tmp_path)),
        patch.object(sound_design.requests, "post", return_value=_Response()) as post,
    ):
        first = sound_design.generate_elevenlabs_sound("sfx", "whoosh")
        second = sound_design.generate_elevenlabs_sound("sfx", "whoosh")

    assert first == second and first.read_bytes() == b"ID3fake-mp3"
    assert post.call_count == 1
    call = post.call_args
    assert call.args[0] == sound_design.ELEVENLABS_SFX_URL
    assert call.kwargs["headers"]["xi-api-key"] == "test-key"
    assert call.kwargs["json"]["duration_seconds"] == sound_design.ELEVENLABS_SFX_SECONDS


def test_music_is_instrumental_and_sized_to_the_clip(tmp_path):
    with (
        patch.object(sound_design, "get_config", return_value=_config(tmp_path)),
        patch.object(sound_design.requests, "post", return_value=_Response()) as post,
    ):
        sound_design.generate_elevenlabs_sound("music", "calm piano worship", duration=93.2)

    body = post.call_args.kwargs["json"]
    assert post.call_args.args[0] == sound_design.ELEVENLABS_MUSIC_URL
    assert body["force_instrumental"] is True
    assert body["music_length_ms"] == 100_000  # 95.2 s rounded up to 5 s steps
    assert "calm piano worship" in body["prompt"]


def test_disabled_or_failing_elevenlabs_falls_back(tmp_path):
    failing = _Response()
    failing.status_code = 402
    with (
        patch.object(sound_design, "get_config", return_value=_config(tmp_path, sounds=("effects",))),
        patch.object(sound_design.requests, "post", return_value=failing) as post,
    ):
        assert sound_design.generate_elevenlabs_sound("music", "epic") is None  # music turned off
        assert post.call_count == 0
        assert sound_design.generate_elevenlabs_sound("sfx", "boom") is None  # HTTP error
        # A refused key is not asked again for that kind.
        assert sound_design.generate_elevenlabs_sound("sfx", "boom") is None
        assert post.call_count == 1
    sound_design._ELEVENLABS_REFUSED.clear()
    with patch.object(sound_design, "get_config", return_value=_config(tmp_path, key=None)):
        assert sound_design.generate_elevenlabs_sound("sfx", "boom") is None  # no key


def test_resolve_prefers_elevenlabs_over_freesound(tmp_path):
    generated = tmp_path / "gen.mp3"
    generated.write_bytes(b"x")
    with (
        patch.object(sound_design, "find_local_audio", return_value=(None, 0)),
        patch.object(sound_design, "generate_elevenlabs_sound", return_value=generated),
        patch.object(sound_design, "search_freesound") as freesound,
    ):
        sound = sound_design.resolve_sound("sfx", "whoosh", "seed")

    assert sound["source"] == "elevenlabs" and sound["path"] == generated
    freesound.assert_not_called()
