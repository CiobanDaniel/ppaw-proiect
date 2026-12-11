import io
import unittest
from zipfile import ZipFile

from backend.services.epub_reader import EpubReadError, extract_epub_sections


def make_book(body, href='chapter.xhtml', package_prefix=''):
    stream = io.BytesIO()
    with ZipFile(stream, 'w') as archive:
        archive.writestr('META-INF/container.xml', '<container xmlns="urn:test"><rootfile full-path="OPS/book.opf"/></container>')
        archive.writestr('OPS/book.opf', package_prefix + '<package xmlns="urn:test"><manifest><item id="one" href="' + href + '" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="one"/></spine></package>')
        archive.writestr('OPS/chapter.xhtml', body)
    return stream.getvalue()


class EpubReaderTests(unittest.TestCase):
    def test_extracts_text_without_active_content(self):
        result = extract_epub_sections(make_book('<html><head><title>ignored</title></head><body><h1>Titlu</h1><p>Bun &amp; bine</p><script>secret()</script></body></html>'))
        self.assertEqual(result, ['Titlu\nBun & bine'])

    def test_rejects_external_resources_and_xml_entities(self):
        for data in (make_book('<p>x</p>', href='https://example.test/x'),
                     make_book('<p>x</p>', package_prefix='<!DOCTYPE x [<!ENTITY x "a">]>')):
            with self.assertRaises(EpubReadError):
                extract_epub_sections(data)
