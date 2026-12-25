"""The offline report pages carry complete English and Chinese text."""

import json
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / 'engine' / 'templates'
PLACEHOLDER = re.compile(r'\{\w+\}')


def catalogue(source):
    match = re.search(r'const ZH = (\{.*?\n\s*\});\n', source, re.S)
    return json.loads(match.group(1)), source[:match.start()] + source[match.end():]


class FixedText(HTMLParser):
    """Collect the text and labels a reader sees before any script runs."""

    def __init__(self):
        super().__init__()
        self.found = []

    def handle_starttag(self, tag, attrs):
        self.found += [value for name, value in attrs if name in ('aria-label', 'placeholder')]

    def handle_data(self, data):
        self.found.append(data.strip())


class ReportLanguageTests(unittest.TestCase):
    def test_every_translated_literal_has_a_chinese_entry(self):
        for name in ('block_report.html', 'suspicious_resample.html'):
            with self.subTest(name):
                zh, code = catalogue((TEMPLATES / name).read_text(encoding='utf-8'))
                literals = re.findall(r"""(?<![\w.])t\(\s*(?:'([^']*)'|"([^"]*)")""", code)
                keys = {single or double for single, double in literals}
                self.assertGreater(len(keys), 30)
                self.assertEqual([], sorted(keys - set(zh)))

    def test_fixed_page_text_has_a_chinese_entry(self):
        allowed = {'G', 'Gible', 'TD', 'English', '中文'}
        for name in ('block_report.html', 'suspicious_resample.html'):
            with self.subTest(name):
                source = (TEMPLATES / name).read_text(encoding='utf-8')
                zh, _ = catalogue(source)
                page = FixedText()
                page.feed(source[source.index('<body>'):source.index('<script')])
                page.close()
                missing = [text for text in page.found if re.search('[A-Za-z]', text)
                           and text not in zh and text not in allowed]
                self.assertEqual([], missing)

    def test_translations_keep_their_placeholders(self):
        for name in ('block_report.html', 'suspicious_resample.html'):
            zh, _ = catalogue((TEMPLATES / name).read_text(encoding='utf-8'))
            for source, target in zh.items():
                self.assertEqual(sorted(PLACEHOLDER.findall(source)),
                                 sorted(PLACEHOLDER.findall(target)), source)


if __name__ == '__main__':
    unittest.main()
