"""Full-movie mode: cut a whole film into back-to-back parts for posting.

Instead of the AI picking the best moments, the entire timeline is split into
consecutive parts of about ``part_seconds``. Each cut is placed at the end of a
spoken sentence when one falls late enough in the part, so a line of dialogue is
not cut in half; stretches without speech are cut on time. Parts are titled
"Part N of M" and carry exact ``keep_ranges`` so rendering cuts precisely.
"""

from typing import Any, Dict, List, Optional

SENTENCE_ENDINGS = (".", "?", "!")
# A part may end at a sentence end anywhere in the last 40% of its length.
EARLIEST_CUT_FRACTION = 0.6
# A last part shorter than this share of a part is merged into the previous one
# (when the merged part still fits the maximum clip length).
SHORT_TAIL_FRACTION = 0.3
MIN_PART_SECONDS = 30


def _sentence_end_times(words: List[Dict[str, Any]]) -> List[float]:
    """End times (seconds) of spoken sentences, nudged into the following pause."""
    ends: List[float] = []
    for index, word in enumerate(words):
        text = str(word.get("text", "")).strip()
        if not text.endswith(SENTENCE_ENDINGS):
            continue
        end = float(word["end"]) / 1000.0
        if index + 1 < len(words):
            next_start = float(words[index + 1]["start"]) / 1000.0
            end = min(end + 0.15, (end + next_start) / 2.0)
        ends.append(end)
    return ends


def _timestamp(seconds: float) -> str:
    whole = int(seconds)
    return f"{whole // 60:02d}:{whole % 60:02d}"


def build_full_movie_segments(
    words: Optional[List[Dict[str, Any]]],
    duration: float,
    part_seconds: float,
    max_part_seconds: float,
    max_parts: int,
) -> List[Dict[str, Any]]:
    """Consecutive parts covering 0..duration, cut at sentence ends where possible."""
    if duration <= 0:
        return []
    part = max(MIN_PART_SECONDS, min(float(part_seconds), float(max_part_seconds)))
    sentence_ends = _sentence_end_times(words or [])

    bounds: List[List[float]] = []
    start = 0.0
    while duration - start > 1.0 and len(bounds) < max_parts:
        limit = min(start + part, duration)
        earliest = start + part * EARLIEST_CUT_FRACTION
        candidates = [end for end in sentence_ends if earliest <= end <= limit]
        cut = candidates[-1] if candidates and limit < duration else limit
        bounds.append([start, cut])
        start = cut

    # A sentence ending within the last second leaves a sliver; keep it in the final part.
    if bounds and duration - bounds[-1][1] <= 1.0:
        bounds[-1][1] = duration

    if len(bounds) >= 2:
        tail_start, tail_end = bounds[-1]
        prev_start = bounds[-2][0]
        if tail_end - tail_start < part * SHORT_TAIL_FRACTION and tail_end - prev_start <= max_part_seconds:
            bounds[-2][1] = tail_end
            bounds.pop()

    total = len(bounds)
    segments: List[Dict[str, Any]] = []
    for number, (part_start, part_end) in enumerate(bounds, 1):
        spoken = [
            str(word.get("text", ""))
            for word in (words or [])
            if part_start <= float(word["start"]) / 1000.0 < part_end
        ]
        segments.append({
            "start_time": _timestamp(part_start),
            "end_time": _timestamp(part_end),
            "keep_ranges": [[round(part_start, 3), round(part_end, 3)]],
            "text": " ".join(spoken),
            "relevance_score": 1.0,
            "reasoning": f"Full movie, part {number} of {total}",
            "virality_score": 0,
            "hook_score": 0,
            "engagement_score": 0,
            "value_score": 0,
            "shareability_score": 0,
            "hook_type": None,
            "hook_title": f"Part {number} of {total}",
            "hook_start_time": None,
            "hook_end_time": None,
        })
    return segments
