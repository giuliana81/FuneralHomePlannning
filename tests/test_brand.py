"""Keep the public-facing brand consistent without changing storage identifiers."""
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

PUBLIC = Path(__file__).resolve().parents[1] / 'public'
OLD_BRAND = re.compile(r'ever\s*guide', re.IGNORECASE)


class VisibleContent(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.text = []
        self.hidden = []
        self.labels = []

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.hidden.append(tag)
        for name, value in attrs:
            if name in ('alt', 'title', 'aria-label', 'placeholder', 'content'):
                self.labels.append(value or '')

    def handle_endtag(self, tag):
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)


class BrandTests(unittest.TestCase):
    def test_public_page_brand(self):
        pages = sorted(PUBLIC.glob('*.html'))
        self.assertGreater(len(pages), 0)
        for page in pages:
            with self.subTest(page=page.name):
                parser = VisibleContent()
                parser.feed(page.read_text(encoding='utf-8'))
                visible = ' '.join(parser.text + parser.labels)
                self.assertNotRegex(visible, OLD_BRAND)
                self.assertIn('HereAfter', visible)
