import sys

try:
    from .. import chapter_images as _implementation
except ImportError:
    import chapter_images as _implementation

sys.modules[__name__] = _implementation
