"""Compatibilitate temporară în timpul reorganizării modulului EPUB."""
try:
    from ..chapter_epubs import *  # noqa: F403
except ImportError:
    from chapter_epubs import *  # noqa: F403
