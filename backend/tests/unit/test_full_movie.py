from src.full_movie import build_full_movie_segments


def _words(sentences):
    """[(start_s, end_s, text)] -> AssemblyAI-style word dicts in milliseconds."""
    return [{"text": text, "start": int(start * 1000), "end": int(end * 1000)} for start, end, text in sentences]


def test_parts_cover_the_whole_video_back_to_back():
    words = _words([(t, t + 0.5, "word." if t % 20 == 19 else "word") for t in range(0, 600)])

    parts = build_full_movie_segments(words, 600.0, 120, 180, 200)

    assert parts[0]["keep_ranges"][0][0] == 0.0
    assert parts[-1]["keep_ranges"][0][1] == 600.0
    for previous, current in zip(parts, parts[1:]):
        assert previous["keep_ranges"][0][1] == current["keep_ranges"][0][0]
    # The last part may absorb a sliver of under a second at the very end.
    assert all(p["keep_ranges"][0][1] - p["keep_ranges"][0][0] <= 121.0 for p in parts)
    assert [p["hook_title"] for p in parts][:2] == ["Part 1 of 5", "Part 2 of 5"]


def test_cuts_land_at_sentence_ends():
    words = _words([(0, 1, "Hello"), (100, 101, "end."), (102, 103, "Next"), (300, 301, "done.")])

    parts = build_full_movie_segments(words, 301.0, 120, 180, 200)

    first_end = parts[0]["keep_ranges"][0][1]
    assert 101.0 <= first_end <= 102.0


def test_silent_video_is_cut_on_time():
    parts = build_full_movie_segments([], 250.0, 60, 180, 200)

    assert [round(p["keep_ranges"][0][1]) for p in parts] == [60, 120, 180, 250]


def test_short_tail_merges_into_previous_part():
    parts = build_full_movie_segments([], 130.0, 60, 180, 200)

    assert len(parts) == 2
    assert parts[-1]["keep_ranges"][0] == [60.0, 130.0]


def test_part_count_is_capped():
    assert len(build_full_movie_segments([], 10_000.0, 60, 180, 5)) == 5
