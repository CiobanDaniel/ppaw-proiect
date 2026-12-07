"""Referințe explicite la imagini în textul formatat al unui capitol."""

import re

IMAGE_REFERENCE = re.compile(r'^\[imagine:([1-9][0-9]{0,9})\][ \t\r]*$', re.MULTILINE)
REVISION_IMAGE_REFERENCE = re.compile(r'^\[imagine-noua:([1-9][0-9]{0,9})\][ \t\r]*$', re.MULTILINE)


def referenced_image_ids(content: str, content_format: str) -> set[int]:
    if content_format != 'markdown':
        return set()
    return {int(match.group(1)) for match in IMAGE_REFERENCE.finditer(content)}


def revision_image_ids(content: str, content_format: str) -> set[int]:
    if content_format != 'markdown':
        return set()
    return {int(match.group(1)) for match in REVISION_IMAGE_REFERENCE.finditer(content)}
