"""Shared media dependencies and rendering constants."""

import os
from pathlib import Path

from typing import List, Dict, Any, Tuple, Optional

import logging

import numpy as np

from concurrent.futures import ThreadPoolExecutor

import json

import re

import uuid

import shutil

import subprocess

import tempfile

import time

import cv2

import assemblyai as aai

import httpx

import srt

from datetime import timedelta

try:
    import whisper as _whisper

    _WHISPER_AVAILABLE = True
except ImportError:  # pragma: no cover - optional transcription backend
    _whisper = None
    _WHISPER_AVAILABLE = False

from ..config import get_config

from ..clip_cleanup import DEFAULT_FILTERED_WORDS, clip_cleanup_enabled

from ..clip_source_map import (
    normalize_source_ranges,
    save_clip_source_ranges,
    source_range_bounds,
)

from ..caption_templates import get_template, CAPTION_TEMPLATES

from ..emoji_captions import POWER_WORDS, annotate_caption_words, normalize_token

from ..font_registry import FONTS_DIR, find_font_path, get_font_family_name

logger = logging.getLogger(__name__)

TRANSCRIPT_CACHE_SCHEMA_VERSION = 2

# "vertical_fill": like "vertical" but every shot fills 9:16 (no letterbox).
VALID_OUTPUT_FORMATS = {"vertical", "vertical_fill", "vertical_pan", "vertical_split", "original"}

EMOJI_FONT_NAME = "Noto Color Emoji"

CLIP_END_SENTENCE_EXTENSION_SECONDS = 5.5

# Matches the analysis cap (ai.MAX_ACCEPTED_CLIP_SECONDS). Rewinding a weak
# opening or finishing a sentence must not turn an accepted clip into a longer one.
MAX_RENDERED_CLIP_SECONDS = float(os.getenv("CLIP_MAX_SECONDS", "60"))

CLIP_END_PADDING_SECONDS = 0.35

CLIP_START_SNAP_WINDOW_SECONDS = 3.0

CLIP_START_LEAD_IN_SECONDS = 0.1

SENTENCE_PAUSE_BOUNDARY_SECONDS = 0.8

HOOK_TEASER_MIN_SECONDS = 1.5

HOOK_TEASER_MAX_SECONDS = 5.0

HOOK_TEASER_MIN_OFFSET_SECONDS = 3.0

# Long pauses are compressed rather than cut out, so speech keeps a natural
# breath between phrases. A junction keeps PAUSE_EDGE_PADDING_SECONDS of silence
# on each side of the cut; with the junction crossfade (at most
# CROSSFADE_MAX_SECONDS, which overlaps the two sides) about
# PAUSE_RETAINED_SILENCE_SECONDS of silence remains audible. The padding is never
# shorter than the crossfade, so the fade only ever blends silence, never words.
PAUSE_RETAINED_SILENCE_SECONDS = 0.4

CROSSFADE_MAX_SECONDS = 0.15

PAUSE_EDGE_PADDING_SECONDS = (PAUSE_RETAINED_SILENCE_SECONDS + CROSSFADE_MAX_SECONDS) / 2

# Dead air kept before the first word and after the last word of a clip. The
# tail is a little longer because word end timings often land before the final
# consonant has decayed.
PAUSE_LEAD_IN_SECONDS = 0.1

PAUSE_TAIL_SECONDS = 0.25

SENTENCE_END_RE = re.compile(r"""[.!?]["')\]}]*$""")

HOOK_TITLE_SECONDS = 4.0

HOOK_TITLE_MIN_SECONDS = 1.5

HOOK_TITLE_TOP_MARGIN_FRAC = 0.07

# Distance from the bottom when top-positioned captions push the title down.
HOOK_TITLE_LOW_MARGIN_FRAC = 0.24

ANALYSIS_SEGMENT_MIN_WORDS = 8

ANALYSIS_SEGMENT_MAX_WORDS = 8

ANALYSIS_SEGMENT_MAX_DURATION_MS = 12_000

ANALYSIS_LONG_UTTERANCE_MAX_WORDS = 24

ANALYSIS_LONG_UTTERANCE_MAX_DURATION_MS = 20_000

ANALYSIS_UTTERANCE_SPLIT_THRESHOLD_MS = 45_000

ANALYSIS_UTTERANCE_SPLIT_THRESHOLD_WORDS = 80

_WHISPER_MODEL_CACHE: Dict[str, Any] = {}

# "veryfast" encodes about twice as fast as "medium"; the lower CRF keeps the
# picture as clean. Override with FINAL_VIDEO_PRESET / FINAL_VIDEO_CRF.
FINAL_VIDEO_CRF = int(os.getenv("FINAL_VIDEO_CRF", "18"))

FINAL_VIDEO_PRESET = os.getenv("FINAL_VIDEO_PRESET", "veryfast")

INTERMEDIATE_CRF = 16

# The intermediate cut is re-encoded by the final pass, so speed beats size here.
INTERMEDIATE_VIDEO_PRESET = os.getenv("INTERMEDIATE_VIDEO_PRESET", "ultrafast")

OUTPUT_FPS = 30

AUDIO_BITRATE = "192k"

LOUDNORM_FILTER = "loudnorm=I=-14:TP=-1.5:LRA=11"

_EMOJI_SUPPORT_CACHE: Optional[bool] = None

FACE_PRESENCE_MIN_AREA = 0.002

# Person (body) fallback for wide shots whose faces are too small to detect.
PERSON_DETECT_UPSCALE = 2.0
PERSON_DETECT_MIN_WEIGHT = 0.5

FACE_RATE_WINDOW = 2.0

FACE_PRESENCE_RATE = 0.25

MIN_LAYOUT_SECONDS = 1.5

LAYOUT_SNAP_WINDOW = 0.6

KENBURNS_ZOOM_DELTA = 0.05

KENBURNS_MIN_SECONDS = 3.0

KENBURNS_SUPERSAMPLE_W = 1620

KENBURNS_SUPERSAMPLE_H = 2880

# Mild luma-only sharpen applied after the 9:16 upscale; vertical crops are
# usually stretched 1.3-2.7x from the source, which softens edges.
UPSCALE_SHARPEN_FILTER = "unsharp=5:5:0.6:5:5:0.0"

VERTICAL_SCALE_CHAIN = f"scale=1080:1920:flags=lanczos,{UPSCALE_SHARPEN_FILTER},setsar=1"
