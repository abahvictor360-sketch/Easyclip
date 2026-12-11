import zipfile

from src.api.routes.tasks import _build_clips_zip, _zip_entry_name


def test_zip_names_are_ordered_and_safe():
    assert _zip_entry_name(3, {"hook_title": 'Faith: "Why?" / Part 2', "filename": "c.mp4"}) == "03 - Faith Why Part 2.mp4"
    assert _zip_entry_name(12, {"hook_title": None, "filename": "clip_12_0101.mp4"}) == "12 - clip_12_0101.mp4"


def test_zip_contains_every_clip(tmp_path):
    first, second = tmp_path / "a.mp4", tmp_path / "b.mp4"
    first.write_bytes(b"one")
    second.write_bytes(b"two")
    target = tmp_path / "all.zip"

    _build_clips_zip([(first, "01 - A.mp4"), (second, "02 - B.mp4")], target)

    with zipfile.ZipFile(target) as archive:
        assert archive.namelist() == ["01 - A.mp4", "02 - B.mp4"]
        assert archive.read("02 - B.mp4") == b"two"
