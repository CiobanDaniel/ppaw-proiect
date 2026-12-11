"""Compatibilitate temporară în timpul reorganizării modulului video."""
try:
    from ..chapter_videos import *  # noqa: F403
except ImportError:
    from chapter_videos import *  # noqa: F403
