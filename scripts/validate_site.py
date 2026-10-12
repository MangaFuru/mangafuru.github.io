"""Validate the checked-in site with Python's standard library; no build step."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
import xml.etree.ElementTree as ET

ORIGIN = 'https://mangafuru.github.io'


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.ids = set()
        self.title = ''
        self.body = ''
        self.jsonld = []
        self.current_json = None
        self.in_title = False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'title':
            self.in_title = True
        if tag == 'script' and a.get('type') == 'application/ld+json':
            self.current_json = ''

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag == 'script' and self.current_json is not None:
            self.jsonld.append(self.current_json)
            self.current_json = None

    def handle_data(self, data):
        self.body += data
        if self.in_title:
            self.title += data
        if self.current_json is not None:
            self.current_json += data

    def attrs(self, tag):
        return [a for t, a in self.tags if t == tag]


def file_for(root, route):
    return root / (route.lstrip('/') + ('index.html' if route.endswith('/') else ''))


def validate(root):
    root = Path(root)
    errors = []
    def fail(route, reason):
        errors.append(f'{route}: {reason}')
    pairs = json.loads((root / 'site-routes.json').read_text())
    routes = [pair[k] for pair in pairs for k in ('zh', 'en')]
    if len(routes) != len(set(routes)):
        fail('site-routes.json', 'duplicate route')
    aliases = [pair['default'] for pair in pairs]
    pages = {}
    for route in routes + aliases + ['/404.html']:
        path = file_for(root, route)
        if not path.is_file():
            fail(route, 'missing route')
        else:
            pages[route] = Page(path.read_text())
    titles = set()
    for pair in pairs:
        if not pair['zh'].startswith('/zh-hant/') or not pair['en'].startswith('/en/') or pair['default'] != pair['en'].removeprefix('/en'):
            fail('site-routes.json', 'incorrect language prefix or default alias')
        alias_file, english_file = file_for(root, pair['default']), file_for(root, pair['en'])
        if alias_file.is_file() and english_file.is_file() and alias_file.read_text() != english_file.read_text():
            fail(pair['default'], 'default alias must match canonical English document')
        expected = {'zh-Hant': ORIGIN + pair['zh'], 'en': ORIGIN + pair['en'], 'x-default': ORIGIN + pair['en']}
        for key, lang in [('zh', 'zh-Hant'), ('en', 'en')]:
            route = pair[key]
            if route not in pages:
                continue
            p = pages[route]
            if not p.attrs('html') or p.attrs('html')[0].get('lang') != lang:
                fail(route, 'incorrect html language')
            if any(a.get('data-t') == ('en' if key == 'zh' else 'zh') for _, a in p.tags):
                fail(route, 'inactive language content remains')
            if not p.title.strip() or p.title in titles:
                fail(route, 'empty or duplicate title')
            titles.add(p.title)
            metas = p.attrs('meta')
            if not any(a.get('name') == 'description' and a.get('content', '').strip() for a in metas):
                fail(route, 'missing description')
            if any(a.get('name', '').lower() == 'robots' and any(x in a.get('content', '').lower() for x in ('noindex', 'none')) for a in metas):
                fail(route, 'unexpected noindex')
            if any(a.get('name', '').lower() == 'keywords' for a in metas):
                fail(route, 'meta keywords are not supported')
            canonical = [a.get('href') for a in p.attrs('link') if a.get('rel') == 'canonical']
            if canonical != [ORIGIN + route]:
                fail(route, 'non-self canonical')
            alternates = [a for a in p.attrs('link') if a.get('rel') == 'alternate']
            if len(alternates) != 3 or {a.get('hreflang'): a.get('href') for a in alternates} != expected:
                fail(route, 'incorrect reciprocal alternates')
            for prop, value in [('og:url', ORIGIN + route), ('og:title', p.title)]:
                if not any(a.get('property') == prop and a.get('content') == value for a in metas):
                    fail(route, f'incorrect {prop}')
            if not any(a.get('property') == 'og:image' and a.get('content', '').startswith(ORIGIN + '/assets/') for a in metas):
                fail(route, 'missing absolute social image')
            for fragment in pair['fragments']:
                if fragment not in p.ids:
                    fail(route, f'missing retained fragment #{fragment}')
            switches = [a for a in p.attrs('a') if 'data-language-link' in a]
            if {a.get('href') for a in switches} != {pair['zh'], pair['en']}:
                fail(route, 'missing paired language links')
            if route in ('/zh-hant/', '/en/') and 'Manga Furu' not in p.body:
                fail(route, 'missing visible brand alias')
            if route in ('/zh-hant/', '/en/') and 'Manga Furu' not in p.title:
                fail(route, 'missing title brand alias')
    for route, p in pages.items():
        for tag, a in p.tags:
            attr = 'src' if tag in ('img', 'script', 'source') else 'href' if tag in ('a', 'link') else None
            value = a.get(attr, '') if attr else ''
            if not value or value.startswith(('mailto:', 'tel:', 'data:')):
                continue
            u = urlsplit(urljoin(ORIGIN + route, value))
            if u.netloc != urlsplit(ORIGIN).netloc:
                continue
            path = unquote(u.path) or '/'
            if not file_for(root, path).is_file():
                fail(route, f'broken {attr}: {value}')
            elif u.fragment and path in pages and unquote(u.fragment) not in pages[path].ids:
                fail(route, f'broken fragment: {value}')
            if tag == 'a' and path in routes and 'data-language-link' not in a and route != '/404.html':
                if (p.attrs('html')[0].get('lang') == 'en') != path.startswith('/en/'):
                    fail(route, f'cross-language navigation: {value}')
    home = pages.get('/')
    if home:
        try:
            data = [json.loads(s) for s in home.jsonld]
            if not any(d.get('@type') == 'WebSite' and d.get('name') == 'MangaFuru' and d.get('alternateName') == 'Manga Furu' and d.get('url') == ORIGIN + '/' for d in data):
                fail('/', 'missing brand structured data')
        except (ValueError, AttributeError):
            fail('/', 'invalid JSON-LD')
        if not any(a.get('name') == 'google-site-verification' and a.get('content') for a in home.attrs('meta')):
            fail('/', 'missing verification metadata')
    if '/404.html' in pages:
        if not {'/zh-hant/', '/en/'}.issubset({a.get('href') for a in pages['/404.html'].attrs('a')}):
            fail('/404.html', 'missing language home exits')
    try:
        tree = ET.fromstring((root / 'sitemap.xml').read_text())
        locs = [e.text for e in tree.findall('{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        if len(locs) != len(routes) or set(locs) != {ORIGIN + r for r in routes}:
            fail('sitemap.xml', 'canonical route mismatch')
    except (OSError, ET.ParseError):
        fail('sitemap.xml', 'missing or malformed XML')
    try:
        locs = (root / 'sitemap.txt').read_text(encoding='utf-8').splitlines()
        if len(locs) != len(routes) or set(locs) != {ORIGIN + r for r in routes}:
            fail('sitemap.txt', 'canonical route mismatch')
    except (OSError, UnicodeError):
        fail('sitemap.txt', 'missing or invalid UTF-8 text sitemap')
    robots = (root / 'robots.txt').read_text()
    if any(f'Sitemap: {ORIGIN}/{name}' not in robots for name in ('sitemap.xml', 'sitemap.txt')) or any(l.strip().lower().startswith('disallow:') and l.split(':', 1)[1].strip() for l in robots.splitlines()):
        fail('robots.txt', 'blocked crawling or missing sitemap')
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    errors = validate(args.root)
    for error in errors:
        print(error)
    print(f'Website validation: {len(errors)} error(s)')
    raise SystemExit(bool(errors))
