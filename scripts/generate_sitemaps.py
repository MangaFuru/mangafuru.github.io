"""Generate canonical XML/text sitemaps from site-routes.json without dependencies."""
import argparse
import json
from pathlib import Path
from xml.sax.saxutils import escape

ORIGIN = 'https://mangafuru.github.io'


def render(pairs):
    if not isinstance(pairs, list) or not pairs:
        raise ValueError('site-routes.json must contain canonical language pairs')
    routes = [pair[key] for pair in pairs for key in ('zh', 'en')]
    if len(routes) != len(set(routes)) or any(
        not pair['zh'].startswith('/zh-hant/') or not pair['en'].startswith('/en/')
        or '?' in pair[key] or '#' in pair[key] or any(c.isspace() for c in pair[key])
        for pair in pairs for key in ('zh', 'en')
    ):
        raise ValueError('sitemap routes must be unique prefixed canonical paths without queries or fragments')
    urls = [ORIGIN + route for route in routes]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += ''.join(f'  <url><loc>{escape(url)}</loc></url>\n' for url in urls)
    xml += '</urlset>\n'
    return {'sitemap.xml': xml, 'sitemap.txt': '\n'.join(urls) + '\n'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--check', action='store_true', help='Fail instead of writing when generated files have drifted')
    args = parser.parse_args()
    try:
        outputs = render(json.loads((args.root / 'site-routes.json').read_text(encoding='utf-8')))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f'Sitemap generation: {error}\n')
    drift = []
    for name, text in outputs.items():
        target = args.root / name
        if args.check:
            if not target.is_file() or target.read_text(encoding='utf-8') != text:
                drift.append(name)
        else:
            target.write_text(text, encoding='utf-8')
    if drift:
        parser.exit(1, f'Sitemap drift: {", ".join(drift)}; run scripts/generate_sitemaps.py\n')
    print('Sitemaps: canonical XML and text match site-routes.json')


if __name__ == '__main__':
    main()
