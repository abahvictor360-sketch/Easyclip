"""Ready-to-post text for a clip: caption, keywords and hashtags.

Written by the configured LLM from what is actually said in the clip, so the
caption stays truthful to the video and in the speaker's language.
"""

import re
from typing import List

from pydantic import BaseModel, Field

MAX_CLIP_TEXT_CHARS = 6000
_HASHTAG_CHARS = re.compile(r"[^0-9A-Za-z_À-￿]+")

POST_COPY_SYSTEM_PROMPT = """You write social media post text for short vertical video clips.

Given what is said in one clip, write:
- "caption": 1-3 short sentences for TikTok, Instagram Reels, YouTube Shorts and Facebook.
  Open with a scroll-stopping first line drawn from the clip's strongest idea (a question,
  a bold claim, or a relatable moment). Then one line that makes people want to watch to
  the end, and a light call to engage (comment, share, save, tag someone). Up to 2 fitting
  emojis are allowed. Stay true to the clip: never invent facts, names, numbers or quotes.
- "keywords": 5-10 search phrases people would type to find this topic (lowercase,
  no "#"). Use them for the YouTube description, tags and on-screen search terms.
- "hashtags": 5-12 hashtags, without the "#". Mix 2-3 broad ones with high reach,
  3-5 niche ones specific to the topic, and 1-2 for the community or format
  (for example sermon clips, shorts). No spaces, no banned or misleading tags.

Write in the same language as the clip. Plain JSON fields only."""


class PostCopy(BaseModel):
    caption: str = Field(description="Ready-to-post caption, 1-3 short sentences.")
    keywords: List[str] = Field(description="5-10 search phrases, lowercase, no '#'.")
    hashtags: List[str] = Field(description="5-12 hashtags without the '#'.")


def _clean_hashtag(tag: str) -> str:
    return _HASHTAG_CHARS.sub("", str(tag).strip().lstrip("#"))


def normalize_post_copy(raw: PostCopy) -> dict:
    """Trim, de-duplicate and cap the model's answer."""
    hashtags: List[str] = []
    for tag in raw.hashtags or []:
        clean = _clean_hashtag(tag)
        if clean and clean.lower() not in {h.lower() for h in hashtags}:
            hashtags.append(clean)
    keywords: List[str] = []
    for word in raw.keywords or []:
        clean = " ".join(str(word).replace("#", " ").split()).lower()
        if clean and clean not in keywords:
            keywords.append(clean)
    caption = " ".join((raw.caption or "").split()) if "\n" not in (raw.caption or "") else (
        "\n".join(" ".join(line.split()) for line in raw.caption.strip().splitlines() if line.strip())
    )
    return {"caption": caption, "keywords": keywords[:10], "hashtags": hashtags[:12]}


def build_post_copy_prompt(clip_text: str, hook_title: str | None, source_title: str | None) -> str:
    parts = []
    if source_title:
        parts.append(f"Full video title: {source_title}")
    if hook_title:
        parts.append(f"Clip headline: {hook_title}")
    parts.append("What is said in the clip:\n" + (clip_text or "").strip()[:MAX_CLIP_TEXT_CHARS])
    return "\n\n".join(parts)


async def generate_post_copy(clip_text: str, hook_title: str | None = None, source_title: str | None = None) -> dict:
    from .ai import run_structured_prompt

    if not (clip_text or "").strip() and not hook_title:
        raise ValueError("This clip has no transcript text to write a caption from.")
    raw = await run_structured_prompt(
        build_post_copy_prompt(clip_text, hook_title, source_title),
        PostCopy,
        POST_COPY_SYSTEM_PROMPT,
    )
    return normalize_post_copy(raw)
