"""Unit tests for scripts/check-links.py and scripts/release-manifest.py."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


links = load("check-links")
manifest = load("release-manifest")

PAGE = "<!doctype html><html><head></head><body>{}</body></html>"


def site(files: dict[str, str]) -> tempfile.TemporaryDirectory:
    tmp = tempfile.TemporaryDirectory()
    for rel, text in files.items():
        path = Path(tmp.name) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp


class CheckLinks(unittest.TestCase):
    def test_valid_internal_links_and_anchors(self):
        with site({
            "index.html": PAGE.format('<a href="/about/">a</a><a href="about/#team">b</a><a href="#top" id="top">c</a><img src="/img/a.svg" alt="">'),
            "about/index.html": PAGE.format('<h2 id="team">Team</h2><a href="../">home</a><a href="/">home</a>'),
            "img/a.svg": "<svg xmlns='http://www.w3.org/2000/svg'/>",
        }) as tmp:
            self.assertEqual(links.main([tmp]), 0)

    def test_missing_page_is_reported(self):
        with site({"index.html": PAGE.format('<a href="/nope/">x</a>')}) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_missing_anchor_is_reported(self):
        with site({
            "index.html": PAGE.format('<a href="/about/#missing">x</a>'),
            "about/index.html": PAGE.format('<h2 id="team">Team</h2>'),
        }) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_missing_resource_is_reported(self):
        with site({"index.html": PAGE.format('<img src="/img/none.png" alt="">')}) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_external_links_are_not_fetched_and_do_not_fail(self):
        with site({"index.html": PAGE.format('<a href="https://doi.org/10.1000/x">x</a><a href="mailto:a@b.cd">m</a>')}) as tmp:
            self.assertEqual(links.main([tmp]), 0)

    def test_absolute_link_to_own_host_is_rejected(self):
        with site({"index.html": PAGE.format('<a href="https://www.invarlab.org/">home</a>')}) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_sitemap_entries_must_exist(self):
        good = '<urlset><url><loc>https://www.invarlab.org/</loc></url></urlset>'
        bad = '<urlset><url><loc>https://www.invarlab.org/ghost/</loc></url></urlset>'
        with site({"index.html": PAGE.format(""), "sitemap.xml": good}) as tmp:
            self.assertEqual(links.main([tmp]), 0)
        with site({"index.html": PAGE.format(""), "sitemap.xml": bad}) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_path_escaping_the_root_is_reported(self):
        with site({"index.html": PAGE.format('<a href="../../etc/passwd">x</a>')}) as tmp:
            self.assertEqual(links.main([tmp]), 1)

    def test_empty_directory_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(links.main([tmp]), 1)


class ReleaseManifest(unittest.TestCase):
    def test_write_then_verify_then_detect_tampering(self):
        with site({"index.html": "<p>hello</p>", "css/a.css": "body{}"}) as tmp, tempfile.TemporaryDirectory() as out_dir:
            out = Path(out_dir) / "manifest.json"
            self.assertEqual(manifest.main([tmp, "--out", str(out)]), 0)

            release = json.loads((Path(tmp) / "release.json").read_text(encoding="utf-8"))
            self.assertEqual(release["schema"], 1)
            self.assertTrue(release["commit"])
            self.assertNotIn("token", json.dumps(release).lower())

            data = json.loads(out.read_text(encoding="utf-8"))
            paths = [f["path"] for f in data["files"]]
            self.assertEqual(paths, sorted(paths))
            self.assertIn("release.json", paths)          # served file is covered
            self.assertNotIn("manifest.json", paths)       # the manifest never hashes itself
            self.assertEqual(data["file_count"], 3)

            self.assertEqual(manifest.main([tmp, "--verify", str(out)]), 0)

            (Path(tmp) / "index.html").write_text("<p>tampered</p>", encoding="utf-8")
            self.assertEqual(manifest.main([tmp, "--verify", str(out)]), 1)

    def test_extra_and_missing_files_fail_verification(self):
        with site({"index.html": "x"}) as tmp, tempfile.TemporaryDirectory() as out_dir:
            out = Path(out_dir) / "manifest.json"
            self.assertEqual(manifest.main([tmp, "--out", str(out)]), 0)
            (Path(tmp) / "extra.html").write_text("y", encoding="utf-8")
            self.assertEqual(manifest.main([tmp, "--verify", str(out)]), 1)
            (Path(tmp) / "extra.html").unlink()
            (Path(tmp) / "index.html").unlink()
            self.assertEqual(manifest.main([tmp, "--verify", str(out)]), 1)

    def test_same_tree_gives_same_digest(self):
        with site({"a.html": "1", "b/c.html": "2"}) as one, site({"b/c.html": "2", "a.html": "1"}) as two:
            self.assertEqual(manifest.tree_digest(manifest.hash_tree(Path(one))), manifest.tree_digest(manifest.hash_tree(Path(two))))

    def test_manifest_inside_site_directory_is_refused(self):
        with site({"index.html": "x"}) as tmp:
            self.assertEqual(manifest.main([tmp, "--out", str(Path(tmp) / "manifest.json")]), 1)

    def test_empty_directory_fails(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out_dir:
            self.assertEqual(manifest.main([tmp, "--out", str(Path(out_dir) / "m.json")]), 1)


if __name__ == "__main__":
    unittest.main()
