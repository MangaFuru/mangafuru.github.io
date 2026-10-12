import json
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('validator', ROOT / 'scripts/validate_site.py')
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


class SiteContract(unittest.TestCase):
    def test_language_prefix_and_english_alias_contract(self):
        pairs = json.loads((ROOT / 'site-routes.json').read_text())
        for pair in pairs:
            self.assertTrue(pair['zh'].startswith('/zh-hant/'))
            self.assertEqual(pair['default'], pair['en'].removeprefix('/en'))
            alias = validator.file_for(ROOT, pair['default']).read_text()
            self.assertEqual(alias, validator.file_for(ROOT, pair['en']).read_text())

    def test_real_site(self):
        self.assertEqual(validator.validate(ROOT), [])

    def test_text_sitemap_canonical_routes(self):
        pairs = json.loads((ROOT / 'site-routes.json').read_text())
        expected = [validator.ORIGIN + pair[k] for pair in pairs for k in ('zh', 'en')]
        self.assertEqual((ROOT / 'sitemap.txt').read_text().splitlines(), expected)

    def test_home_title_exposes_brand_alias(self):
        for route in ('/en/', '/zh-hant/'):
            page = validator.Page(validator.file_for(ROOT, route).read_text())
            self.assertIn('Manga Furu', page.title)

    def test_local_file_sections_are_directly_addressable(self):
        for lang in ('en', 'zh-hant'):
            page = validator.Page((ROOT / lang / 'guides/local-files-ios.html').read_text())
            self.assertTrue({'cbz', 'epub', 'pdf', 'import'}.issubset(page.ids))

    def check_mutation(self, path, old=None, new=None, expected=''):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            shutil.copytree(ROOT, root, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.git'))
            target = root / path
            if old is None:
                target.unlink()
            else:
                text = target.read_text()
                self.assertIn(old, text)
                target.write_text(text.replace(old, new))
            self.assertTrue(any(expected in e for e in validator.validate(root)), expected)

    def test_default_alias_drift(self):
        self.check_mutation('faq.html', 'lang="en"', 'lang="zh-Hant"', 'default alias must match')

    def test_missing_chinese(self):
        self.check_mutation('zh-hant/faq.html', expected='/zh-hant/faq.html: missing route')

    def test_missing_english(self):
        self.check_mutation('en/faq.html', expected='/en/faq.html: missing route')

    def test_cross_language_canonical(self):
        self.check_mutation('en/faq.html', 'rel="canonical" href="https://mangafuru.github.io/en/faq.html"', 'rel="canonical" href="https://mangafuru.github.io/faq.html"', '/en/faq.html: non-self canonical')

    def test_wrong_alternate(self):
        self.check_mutation('en/faq.html', 'hreflang="zh-Hant"', 'hreflang="zh-Hans"', '/en/faq.html: incorrect reciprocal alternates')

    def test_lost_anchor(self):
        self.check_mutation('zh-hant/getting-started.html', 'id="komga"', 'id="removed"', 'missing retained fragment #komga')

    def test_sitemap_drift(self):
        self.check_mutation('sitemap.xml', '<loc>https://mangafuru.github.io/en/</loc>', '<loc>https://mangafuru.github.io/404.html</loc>', 'sitemap.xml: canonical route mismatch')

    def test_missing_text_sitemap(self):
        self.check_mutation('sitemap.txt', expected='sitemap.txt: missing')

    def test_text_sitemap_alias(self):
        self.check_mutation('sitemap.txt', 'https://mangafuru.github.io/en/\n', 'https://mangafuru.github.io/\n', 'sitemap.txt: canonical route mismatch')

    def test_duplicate_text_sitemap(self):
        self.check_mutation('sitemap.txt', 'https://mangafuru.github.io/zh-hant/\n', 'https://mangafuru.github.io/en/\n', 'sitemap.txt: canonical route mismatch')

    def test_broken_asset(self):
        self.check_mutation('en/faq.html', '/assets/styles.css', '/assets/missing.css', 'broken href: /assets/missing.css')

    def test_noindex(self):
        self.check_mutation('en/faq.html', '<head>', '<head><meta name="robots" content="noindex">', 'unexpected noindex')


if __name__ == '__main__':
    unittest.main()
