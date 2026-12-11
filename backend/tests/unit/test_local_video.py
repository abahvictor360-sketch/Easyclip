from pathlib import Path

import pytest

from src import local_video


@pytest.fixture
def shared(tmp_path, monkeypatch):
    mount = tmp_path / "downloads"
    (mount / "VIDS").mkdir(parents=True)
    (mount / "VIDS" / "film.mp4").write_bytes(b"video")
    (mount / "notes.txt").write_text("x")
    monkeypatch.setenv(
        "HOST_PATH_MAP",
        f"C:/Users/Me/Downloads={mount};/Users/me/Movies={tmp_path / 'movies'}",
    )
    return mount


@pytest.mark.parametrize(
    "text, expected",
    [
        ('"C:\\Users\\Me\\Downloads\\VIDS\\film.mp4"', True),
        ("/Users/me/Movies/film.mov", True),
        ("\\\\server\\share\\film.mp4", True),
        ("https://youtu.be/abc", False),
        ("upload://abc.mp4", False),
    ],
)
def test_is_local_path(text, expected):
    assert local_video.is_local_path(text) is expected


def test_windows_copy_as_path_maps_into_the_mount(shared):
    # Quotes from "Copy as path" and a different drive-letter case still match.
    mapped = local_video.resolve_host_video('"c:\\Users\\Me\\Downloads\\VIDS\\film.mp4"')
    assert mapped == (shared / "VIDS" / "film.mp4").resolve()


def test_paths_outside_shared_folders_are_refused(shared):
    with pytest.raises(ValueError, match="shared folders"):
        local_video.resolve_host_video("C:\\Windows\\System32\\film.mp4")
    with pytest.raises(ValueError, match="shared folders"):
        local_video.resolve_host_video("C:\\Users\\Me\\Downloads\\..\\secret\\film.mp4")


def test_non_video_and_missing_files_are_refused(shared):
    with pytest.raises(ValueError, match="not a supported video"):
        local_video.resolve_host_video("C:\\Users\\Me\\Downloads\\notes.txt")
    with pytest.raises(ValueError, match="not found"):
        local_video.resolve_host_video("C:\\Users\\Me\\Downloads\\VIDS\\gone.mp4")


def test_copy_happens_once(shared, tmp_path, monkeypatch):
    monkeypatch.setenv("TEMP_DIR", str(tmp_path / "work"))
    monkeypatch.setattr(local_video, "get_config", lambda: type("C", (), {"temp_dir": str(tmp_path / "work")})())
    first = local_video.copy_host_video("C:\\Users\\Me\\Downloads\\VIDS\\film.mp4")
    second = local_video.copy_host_video("C:\\Users\\Me\\Downloads\\VIDS\\film.mp4")
    assert first == second and first.read_bytes() == b"video"
    assert Path(first).parent == tmp_path / "work" / "uploads"
