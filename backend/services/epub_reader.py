"""Extrage textul din EPUB fără a executa HTML sau a accesa rețeaua."""

from html.parser import HTMLParser
from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

MAX_XML_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 8 * 1024 * 1024
MAX_SECTIONS = 200


class EpubReadError(ValueError):
    pass


def read_xml(archive, path):
    entry = archive.getinfo(path)
    if entry.file_size > MAX_XML_BYTES:
        raise EpubReadError('Fișierul EPUB conține un document prea mare.')
    data = archive.read(entry).decode('utf-8-sig')
    if '\x00' in data or '<!DOCTYPE' in data.upper() or '<!ENTITY' in data.upper():
        raise EpubReadError('Declarațiile XML nu sunt acceptate.')
    return ElementTree.fromstring(data)


def archive_path(base, href):
    parts = urlsplit(href)
    if parts.scheme or parts.netloc or parts.query:
        raise EpubReadError('Referințele externe nu sunt acceptate.')
    path = unquote(parts.path)
    if not path or '\\' in path or ':' in path or PurePosixPath(path).is_absolute():
        raise EpubReadError('Cale EPUB invalidă.')
    segments = list(PurePosixPath(base).parts)
    for part in PurePosixPath(path).parts:
        if part == '..':
            if not segments:
                raise EpubReadError('Cale EPUB invalidă.')
            segments.pop()
        elif part != '.':
            segments.append(part)
    return '/'.join(segments)


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {'script', 'style', 'head', 'svg', 'iframe', 'object'}:
            self.hidden += 1
        elif not self.hidden and tag in {'p', 'div', 'br', 'li', 'h1', 'h2', 'h3', 'h4', 'blockquote'}:
            self.parts.append('\n')

    def handle_endtag(self, tag):
        if tag in {'script', 'style', 'head', 'svg', 'iframe', 'object'} and self.hidden:
            self.hidden -= 1
        elif not self.hidden and tag in {'p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'blockquote'}:
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def extract_epub_sections(data):
    try:
        with ZipFile(BytesIO(data)) as archive:
            container = read_xml(archive, 'META-INF/container.xml')
            root = container.find('.//{*}rootfile')
            if root is None:
                raise EpubReadError('EPUB-ul nu are un pachet de conținut.')
            opf_path = archive_path('', root.attrib.get('full-path', ''))
            package = read_xml(archive, opf_path)
            base = str(PurePosixPath(opf_path).parent)
            manifest = {item.attrib.get('id'): item.attrib for item in package.findall('.//{*}manifest/{*}item')}
            spine = package.findall('.//{*}spine/{*}itemref')
            if not spine or len(spine) > MAX_SECTIONS:
                raise EpubReadError('Numărul de secțiuni EPUB nu este acceptat.')
            sections, total = [], 0
            for ref in spine:
                item = manifest.get(ref.attrib.get('idref'))
                if not item or item.get('media-type') not in {'application/xhtml+xml', 'text/html'}:
                    continue
                path = archive_path(base, item.get('href', ''))
                entry = archive.getinfo(path)
                total += entry.file_size
                if entry.file_size > MAX_XML_BYTES or total > MAX_TOTAL_BYTES:
                    raise EpubReadError('Conținutul EPUB este prea mare pentru citire în browser.')
                parser = TextExtractor()
                parser.feed(archive.read(entry).decode('utf-8-sig', errors='replace'))
                text = '\n'.join(line.strip() for line in ''.join(parser.parts).splitlines() if line.strip())
                sections.append(text)
            if not sections:
                raise EpubReadError('Nu există secțiuni de text compatibile în EPUB.')
            return sections
    except (BadZipFile, KeyError, ElementTree.ParseError, UnicodeError, OSError, RuntimeError) as exc:
        raise EpubReadError('EPUB-ul nu poate fi citit în browser.') from exc
