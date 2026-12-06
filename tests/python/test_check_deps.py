"""Unit tests for scripts/check-deps.py.

Run from the repository root:
    python -m unittest discover -s tests/python -v
"""
import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module  # dataclasses need the module registered
    spec.loader.exec_module(module)
    return module


deps = load("check-deps")


def rules(html: str) -> list[str]:
    return [v.rule for v in deps.check_html_text(f"<!doctype html><html><head></head><body>{html}</body></html>")]


class AllowedContent(unittest.TestCase):
    def test_ordinary_external_links_are_allowed(self):
        self.assertEqual(rules('<a href="https://doi.org/10.1000/xyz">DOI</a>'), [])
        self.assertEqual(rules('<a href="https://arxiv.org/abs/2401.00001" rel="noopener">arXiv</a>'), [])

    def test_mailto_and_fragment_links_are_allowed(self):
        self.assertEqual(rules('<a href="mailto:someone@invarlab.com">mail</a><a href="#main">skip</a>'), [])

    def test_local_resources_are_allowed(self):
        html = (
            '<link rel="stylesheet" href="/css/main.css">'
            '<link rel="icon" href="/favicon.ico">'
            '<script src="/js/main.js" defer></script>'
            '<img src="/img/a.webp" srcset="/img/a.webp 1x, ../img/a@2x.webp 2x" alt="">'
            '<img src="data:image/png;base64,AAAA" alt="">'
        )
        self.assertEqual(rules(html), [])

    def test_absolute_metadata_is_allowed(self):
        head = (
            '<link rel="canonical" href="https://www.invarlab.com/research/">'
            '<link rel="alternate" hreflang="zh-CN" href="https://www.invarlab.com/zh/research/">'
            '<meta property="og:image" content="https://www.invarlab.com/img/og.png">'
            '<meta property="og:url" content="https://www.invarlab.com/research/">'
        )
        self.assertEqual(rules(head), [])

    def test_json_ld_may_contain_urls(self):
        html = '<script type="application/ld+json">{"@context":"https://schema.org","url":"https://www.invarlab.com/"}</script>'
        self.assertEqual(rules(html), [])

    def test_inline_script_without_network_use_is_allowed(self):
        self.assertEqual(rules("<script>document.documentElement.classList.add('js');</script>"), [])

    def test_svg_namespace_strings_are_not_requests(self):
        self.assertEqual(deps.check_js_text('var ns = "http://www.w3.org/2000/svg";'), [])


class RejectedContent(unittest.TestCase):
    def test_external_script(self):
        self.assertIn("external-resource", rules('<script src="https://cdn.jsdelivr.net/npm/x.js"></script>'))

    def test_protocol_relative_script(self):
        self.assertIn("external-resource", rules('<script src="//www.googletagmanager.com/gtag/js"></script>'))

    def test_external_stylesheet(self):
        self.assertIn("external-resource", rules('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter">'))

    def test_preconnect_and_dns_prefetch(self):
        self.assertIn("external-resource", rules('<link rel="preconnect" href="https://fonts.gstatic.com">'))
        self.assertIn("external-resource", rules('<link rel="dns-prefetch" href="//example.net">'))

    def test_external_image_and_srcset(self):
        self.assertIn("external-resource", rules('<img src="https://img.example.net/a.png" alt="">'))
        self.assertIn("external-resource", rules('<img src="/a.png" srcset="/a.png 1x, https://img.example.net/a@2x.png 2x" alt="">'))
        self.assertIn("external-resource", rules('<picture><source srcset="https://img.example.net/a.avif"><img src="/a.png" alt=""></picture>'))

    def test_absolute_resource_on_own_host_is_rejected(self):
        # would make the China mirror load from the international host
        self.assertIn("external-resource", rules('<img src="https://www.invarlab.com/img/a.png" alt="">'))

    def test_external_iframe(self):
        self.assertIn("external-resource", rules('<iframe src="https://www.youtube.com/embed/abc"></iframe>'))

    def test_mixed_content(self):
        self.assertIn("mixed-content", rules('<img src="http://img.example.net/a.png" alt="">'))
        self.assertIn("mixed-content", rules('<script src="http://example.net/a.js"></script>'))

    def test_insecure_link_and_metadata(self):
        self.assertIn("insecure-link", rules('<a href="http://example.net/">plain http</a>'))
        self.assertIn("insecure-metadata", rules('<link rel="canonical" href="http://www.invarlab.com/">'))

    def test_css_import_and_url_in_style_element(self):
        self.assertIn("external-css", rules('<style>@import url("https://fonts.googleapis.com/css?family=A");</style>'))
        self.assertIn("external-css", rules("<style>@import 'https://example.net/a.css';</style>"))
        self.assertIn("external-css", rules("<style>body{background:url(https://example.net/a.png)}</style>"))
        self.assertIn("external-css", rules("<style>@font-face{font-family:A;src:url(//example.net/a.woff2)}</style>"))

    def test_css_url_in_style_attribute(self):
        self.assertIn("external-css", rules('<div style="background-image:url(\'https://example.net/a.png\')"></div>'))

    def test_css_file(self):
        found = [v.rule for v in deps.check_css_text("@import url(https://example.net/a.css); a{background:url(/ok.png)}")]
        self.assertEqual(found, ["external-css"])
        self.assertEqual(deps.check_css_text("a{background:url(/ok.png)} b{background:url('../img/b.svg')}"), [])
        self.assertEqual(deps.check_css_text("/* url(https://example.net/commented.png) */ a{color:red}"), [])

    def test_dynamic_requests_in_scripts(self):
        self.assertIn("dynamic-request", rules("<script>fetch('/api')</script>"))
        self.assertIn("dynamic-request", rules("<script>new WebSocket('wss://example.net')</script>"))
        self.assertIn("dynamic-request", rules("<script>var x = new XMLHttpRequest();</script>"))
        self.assertIn("dynamic-request", rules("<script>navigator.sendBeacon('/t')</script>"))
        self.assertIn("dynamic-request", rules("<script>import('/js/more.js')</script>"))
        self.assertIn("external-url-in-script", rules("<script>var u = 'https://example.net/collect';</script>"))
        self.assertIn("dynamic-request", rules('<button onclick="fetch(\'/x\')">x</button>'))

    def test_js_file(self):
        found = {v.rule for v in deps.check_js_text("const s=document.createElement('script');s.src='//hm.baidu.com/hm.js';")}
        self.assertIn("external-url-in-script", found)
        self.assertEqual(deps.check_js_text("document.documentElement.classList.add('js');"), [])

    def test_tracking_attributes_forms_and_redirects(self):
        self.assertIn("tracking-attribute", rules('<a href="/x/" ping="https://example.net/t">x</a>'))
        self.assertIn("form-not-allowed", rules('<form action="https://example.net/submit"><input name="q"></form>'))
        self.assertIn("cross-origin-redirect", rules('<meta http-equiv="refresh" content="0; url=https://www.invarlab.com/">'))
        self.assertIn("external-base", rules('<base href="https://www.invarlab.com/">'))

    def test_relative_og_image_is_rejected(self):
        self.assertIn("metadata-url", rules('<meta property="og:image" content="/img/og.png">'))

    def test_invalid_json_ld(self):
        self.assertIn("invalid-json", rules('<script type="application/ld+json">{not json}</script>'))

    def test_svg_external_reference(self):
        found = [v.rule for v in deps.check_html_text('<svg xmlns="http://www.w3.org/2000/svg"><image href="https://example.net/a.png"/><use href="#ok"/></svg>')]
        self.assertEqual(found, ["external-resource"])

    def test_known_third_party_is_named(self):
        violations = deps.check_html_text('<script src="https://www.google-analytics.com/analytics.js"></script>')
        self.assertIn("Google Analytics", violations[0].detail)


class TreeBehaviour(unittest.TestCase):
    def test_missing_directory_fails(self):
        self.assertEqual(deps.main(["/definitely/not/here"]), 1)

    def test_empty_directory_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(deps.main([tmp]), 1)

    def test_clean_tree_passes_and_dirty_tree_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text('<!doctype html><html><head><link rel="stylesheet" href="/a.css"></head><body><a href="https://doi.org/x">d</a></body></html>', encoding="utf-8")
            (root / "a.css").write_text("body{color:#000}", encoding="utf-8")
            self.assertEqual(deps.main([tmp]), 0)
            (root / "b.js").write_text("fetch('https://example.net/')", encoding="utf-8")
            self.assertEqual(deps.main([tmp]), 1)

    def test_unreadable_html_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "index.html").write_bytes(b"\xff\xfe\xfa not utf-8 \x80")
            self.assertEqual(deps.main([tmp]), 1)


if __name__ == "__main__":
    unittest.main()
