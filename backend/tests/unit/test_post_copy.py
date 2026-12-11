import pytest

from src.post_copy import PostCopy, build_post_copy_prompt, generate_post_copy, normalize_post_copy


def test_normalize_cleans_hashtags_and_keywords():
    raw = PostCopy(
        caption="  When your  agent   pushes too far 😳\nWould you go home? ",
        keywords=["Christmas Movie", "christmas movie", "#hallmark"],
        hashtags=["#ChristmasMovie", "christmas movie", "ChristmasMovie", "#fyp!", ""],
    )

    result = normalize_post_copy(raw)

    assert result["caption"] == "When your agent pushes too far 😳\nWould you go home?"
    assert result["keywords"] == ["christmas movie", "hallmark"]
    # "#", spaces and punctuation go; duplicates differing only in case collapse.
    assert result["hashtags"] == ["ChristmasMovie", "fyp"]


def test_lists_are_capped():
    raw = PostCopy(caption="x", keywords=[f"k{i}" for i in range(20)], hashtags=[f"h{i}" for i in range(30)])

    result = normalize_post_copy(raw)

    assert len(result["keywords"]) == 10 and len(result["hashtags"]) == 12


def test_prompt_includes_clip_context():
    prompt = build_post_copy_prompt("We are stronger together.", "Faith over fear", "Sunday sermon")

    assert "Sunday sermon" in prompt and "Faith over fear" in prompt and "stronger together" in prompt


@pytest.mark.asyncio
async def test_empty_clip_is_refused():
    with pytest.raises(ValueError):
        await generate_post_copy("   ", None)
