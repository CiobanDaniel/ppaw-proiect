import io
import unittest
from zipfile import ZipFile, ZIP_DEFLATED

from backend.chapter_epubs import looks_like_epub


def make_epub(extra=None, compressed_mimetype=False):
    stream = io.BytesIO()
    with ZipFile(stream, 'w') as archive:
        archive.writestr('mimetype', b'application/epub+zip', compress_type=ZIP_DEFLATED if compressed_mimetype else 0)
        archive.writestr('META-INF/container.xml', '<container/>')
        if extra:
            archive.writestr(extra, 'content')
    return stream.getvalue()


class EpubValidationTests(unittest.TestCase):
    def test_accepts_minimal_container(self):
        self.assertTrue(looks_like_epub(make_epub()))

    def test_rejects_bad_archive_and_unsafe_names(self):
        for data in (b'not-a-zip', make_epub('../escape'), make_epub('C:\\bad'), make_epub(compressed_mimetype=True)):
            self.assertFalse(looks_like_epub(data))
