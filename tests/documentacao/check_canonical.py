"""Validate that every built page uses the canonical domain.

Canonical, og:url and sitemap URLs derive from DOCS_URL/DOCS_BASE_URL at
build time. A stale value (e.g. the old havaianasdestruido.github.io) would
silently point every page at the wrong domain, so this check fails the build
if any canonical/og:url/sitemap URL does not start with the expected origin
or still mentions github.io. It also checks the CNAME file that declares
the custom domain to GitHub Pages.
"""
import os
from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'website' / 'build'
DOCS_URL = os.environ.get('DOCS_URL', 'https://pato.is-a.dev').rstrip('/')
BASE_URL = os.environ.get('DOCS_BASE_URL', '/BASICGOL/')
EXPECTED_PREFIX = DOCS_URL + BASE_URL
OLD_DOMAIN = 'github.io'


class CanonicalParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.canonical = None
        self.og_url = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == 'link' and attributes.get('rel') == 'canonical':
            self.canonical = attributes.get('href')
        if tag == 'meta' and attributes.get('property') == 'og:url':
            self.og_url = attributes.get('content')


def check_url(url, page):
    assert url, f'Missing canonical/og:url: {page}'
    assert OLD_DOMAIN not in url, f'Old domain in URL: {page}: {url}'
    assert url.startswith(EXPECTED_PREFIX), (
        f'URL outside canonical domain: {page}: {url} '
        f'(expected prefix {EXPECTED_PREFIX})')


def main():
    assert BUILD.is_dir(), f'Build directory not found: {BUILD}'
    pages = sorted(BUILD.rglob('*.html'))
    assert pages, 'No HTML pages found in build'
    for page in pages:
        parser = CanonicalParser()
        parser.feed(page.read_text(encoding='utf-8'))
        check_url(parser.canonical, page)
        if parser.og_url is not None:
            check_url(parser.og_url, page)

    sitemap = BUILD / 'sitemap.xml'
    assert sitemap.is_file(), f'Sitemap not found: {sitemap}'
    sitemap_text = sitemap.read_text(encoding='utf-8')
    assert OLD_DOMAIN not in sitemap_text, 'Old domain in sitemap.xml'
    locations = re.findall(r'<loc>([^<]+)</loc>', sitemap_text)
    assert locations, 'No <loc> entries in sitemap.xml'
    for location in locations:
        check_url(location, sitemap)

    cname = BUILD / 'CNAME'
    assert cname.is_file(), f'CNAME not found: {cname}'
    assert cname.read_text(encoding='utf-8').strip() == 'pato.is-a.dev', (
        'CNAME does not declare pato.is-a.dev')

    print(f'Canonicals verified in {len(pages)} pages and {len(locations)} sitemap URLs')


if __name__ == '__main__':
    main()
