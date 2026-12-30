import contextlib
import io
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sitemap  # noqa: E402

NS = {"s": sitemap.XMLNS}


def page(uri, head="", **keys):
    path = keys.pop("path", uri.lstrip("/"))
    return {"uri": uri, "url": uri, "path": path, "_html": f"<html><head>{head}</head><body></body></html>", **keys}


class SitemapTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def build(self, *pages, settings=None, posts=(), **site):
        site = {"url": "https://example.com", "name": "Example", **site}
        site.update(pages=list(pages), collections=[{"name": "posts", "pages": list(posts)}] if posts else [])
        if settings is not None:
            site["sitemap"] = settings
        for p in [*pages, *posts]:
            file = self.out / p["uri"].lstrip("/")
            if p["uri"].endswith("/"):
                file /= "index.html"
            elif not file.suffix:
                file = file.with_suffix(".html")
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(p["_html"])
        with contextlib.redirect_stdout(io.StringIO()) as output:
            sitemap.after_build(site, self.out)
        self.log = output.getvalue()

    def read(self, name="sitemap.xml"):
        return (self.out / name).read_text(encoding="utf-8")

    def locs(self, name="sitemap.xml"):
        found = ET.fromstring(self.read(name).encode()).iterfind(".//s:loc", NS)
        return [loc.text.removeprefix("https://example.com") for loc in found]

    def lastmods(self, name="sitemap.xml"):
        return [e.text for e in ET.fromstring(self.read(name).encode()).iterfind(".//s:lastmod", NS)]

    # Defaults

    def test_defaults(self):
        self.build(page("/about.html"), page("/index.html"), page("/docs/index.html"), page("/a b&c.html"))
        self.assertEqual(self.locs(), ["/", "/a%20b&c.html", "/about.html", "/docs/"])
        self.assertIn("Sitemap: https://example.com/sitemap.xml\n", self.read("robots.txt"))
        self.assertTrue(self.read("llms.txt").startswith("# Example\n"))

    def test_leaves_out_what_should_not_be_indexed(self):
        self.build(
            page("/404.html"), page("/style.css"), page("/off.html", sitemap=False),
            page("/hidden.html", '<meta name="robots" content="noindex, follow">'),
            page("/copy.html", '<link rel="canonical" href="https://example.com/real.html">'),
            page("/old.html", '<meta http-equiv="refresh" content="0; url=/real.html">'),
            page("/real.html"),
        )
        self.assertEqual(self.locs(), ["/real.html"])

    def test_page_can_be_forced_in(self):
        self.build(page("/404.html", sitemap=True), page("/feed.xml", sitemap={"priority": 0.2}))
        self.assertEqual(self.locs(), ["/404.html", "/feed.xml"])
        self.assertIn("<priority>0.2</priority>", self.read())

    def test_uses_the_canonical_form_of_the_address(self):
        self.build(page("/about.html", '<link rel=canonical href="/about">'),
                   page("/index.html", '<link rel=canonical href="https://example.com/index.html">'))
        self.assertEqual(self.locs(), ["/index.html", "/about"])

    def test_uri_without_extension(self):
        self.build(page("/about"), page("/docs/"))
        self.assertEqual(self.locs(), ["/about", "/docs/"])

    def test_baseurl(self):
        self.build(page("/index.html"), baseurl="/blog")
        self.assertEqual(self.locs(), ["/blog/"])
        self.assertFalse((self.out / "robots.txt").exists())

    def test_without_url(self):
        self.build(page("/a.html", title="A"), url=None)
        self.assertFalse((self.out / "sitemap.xml").exists())
        self.assertIn("needs `url`", self.log)
        self.assertIn("- [A](/a.html)", self.read("llms.txt"))

    # lastmod

    def test_lastmod(self):
        self.build(page("/a.html", date=date(2026, 1, 2)), page("/b.html", date=date(2026, 1, 2), updated="2026-03-04"),
                   page("/c.html", date=date.today() + timedelta(days=9)), page("/d.html", date="soon"),
                   page("/e.html", lastmod="2026-05-06T07:08:09Z"), page("/f.html"))
        self.assertEqual(self.lastmods(), ["2026-01-02", "2026-03-04", "2026-05-06T07:08:09+00:00"])
        self.assertIn("'soon' is not a date", self.log)

    def test_lastmod_off(self):
        self.build(page("/a.html", date=date(2026, 1, 2)), settings={"lastmod": False})
        self.assertEqual(self.lastmods(), [])

    # Settings

    def test_paths_with_their_own_settings(self):
        self.build(page("/a.html"), page("/drafts/b.html"), posts=[page("/2026/x.html", path="posts/x.md")], settings={
            "exclude": ["drafts/"],
            "paths": ["/main.xml", {"path": "/maps/posts.xml", "include": "posts"}],
        })
        self.assertEqual(self.locs("main.xml"), ["/a.html", "/2026/x.html"])
        self.assertEqual(self.locs("maps/posts.xml"), ["/2026/x.html"])
        self.assertFalse((self.out / "llms.txt").exists())
        self.assertEqual(self.read("robots.txt").count("Sitemap: "), 2)

    def test_patterns(self):
        pages = [page("/a.html"), page("/x/a.html"), page("/x/y/b.html")]
        for pattern, left in [("a.html", ["/x/y/b.html"]), ("./a.html", ["/x/a.html", "/x/y/b.html"]),
                              ("x", ["/a.html"]), ("**/y/*", ["/a.html", "/x/a.html"]), ("a.html/", None)]:
            self.build(*pages, settings={"exclude": [pattern]})
            self.assertEqual(self.locs(), left or ["/a.html", "/x/a.html", "/x/y/b.html"], pattern)

    def test_extra_urls(self):
        self.build(settings={"urls": ["/files/a.pdf", {"url": "https://example.com/app/", "lastmod": "2026-01-01"}]})
        self.assertEqual(self.locs(), ["/files/a.pdf", "/app/"])
        self.assertEqual(self.lastmods(), ["2026-01-01"])

    def test_strip_settings(self):
        self.build(page("/a.html"), page("/index.html"), settings={"strip_extension": True, "strip_index": True})
        self.assertEqual(self.locs(), ["/", "/a"])
        self.build(page("/index.html"), settings={"strip_index": False})
        self.assertEqual(self.locs(), ["/index.html"])

    def test_mistakes_are_reported(self):
        for settings, message in [({"exlcude": []}, "no setting `exlcude`"), ({"max_urls": 0}, "`max_urls`"),
                                  ("/../a.xml", "`path`"), ("https://example.com/a.xml", "`path`"),
                                  ("/a.json", "set `format`"), (["/a.xml", "a.xml"], "more than one"),
                                  ({"changefreq": "often"}, "`changefreq`"), ({"page_path": "/a.xml"}, "{n}"), (5, "must be")]:
            self.build(page("/a.html"), settings=settings)
            self.assertIn(message, self.log)
            self.assertFalse(list(self.out.glob("*.xml")))
        self.build(settings=False)
        self.assertEqual(self.log, "")

    # Several files

    def test_pagination(self):
        pages = [page(f"/{n}.html", date=date(2026, 1, n)) for n in range(1, 6)]
        self.build(*pages, settings={"max_urls": 2})
        self.assertEqual(self.locs(), ["/sitemap-1.xml", "/sitemap-2.xml", "/sitemap-3.xml"])
        self.assertEqual(self.lastmods(), ["2026-01-02", "2026-01-04", "2026-01-05"])
        self.assertIn("<sitemapindex", self.read())
        self.assertEqual([self.locs(f"sitemap-{n}.xml") for n in (1, 2, 3)],
                         [["/1.html", "/2.html"], ["/3.html", "/4.html"], ["/5.html"]])
        self.assertEqual(self.read("robots.txt").count("Sitemap: "), 1)
        self.build(*pages[:3], settings={"max_urls": 2})
        self.assertFalse((self.out / "sitemap-3.xml").exists())
        self.build(*pages[:2], settings={"max_urls": 2})
        self.assertEqual(self.locs(), ["/1.html", "/2.html"])
        self.assertFalse((self.out / "sitemap-1.xml").exists())

    def test_page_path(self):
        self.build(page("/a.html"), page("/b.html"), settings={"max_urls": 1, "page_path": "/maps/{n}.xml"})
        self.assertEqual(self.locs(), ["/maps/1.xml", "/maps/2.xml"])
        self.assertEqual(self.locs("maps/2.xml"), ["/b.html"])

    def test_splits_by_size(self):
        self.assertEqual([len(p) for p in sitemap._split(["x" * 20_000_000] * 5, 50_000)], [2, 2, 1])

    # The site's own files

    def test_own_files_are_kept(self):
        (self.out / "sitemap.xml").write_text("mine")
        (self.out / "robots.txt").write_text("User-agent: *\nDisallow: /x\n")
        self.build(page("/a.html"))
        self.assertEqual(self.read(), "mine")
        self.assertNotIn("Sitemap", self.read("robots.txt"))

    def test_robots_line_is_added_once(self):
        (self.out / "robots.txt").write_text("User-agent: *\nDisallow: /x")
        self.build(page("/a.html"))
        self.build(page("/a.html"))
        self.assertEqual(self.read("robots.txt"),
                         "User-agent: *\nDisallow: /x\n\nSitemap: https://example.com/sitemap.xml\n")

    def test_robots_off(self):
        self.build(page("/a.html"), settings={"robots": False})
        self.assertFalse((self.out / "robots.txt").exists())

    # llms.txt

    def test_llms_txt(self):
        self.build(
            page("/index.html", "<title>Example</title>"),
            page("/a_(b).html", '<title>A [b] - Example</title><meta name="description" content="About  a.">'),
            page("/c.html", '<meta name="description" content="All of it.">', title="C"),
            posts=[page("/posts/new.html", title="New"), page("/posts/old.html", title="Old")],
            description="All of it.",
        )
        self.assertEqual(self.read("llms.txt"), """\
# Example

> All of it.

## Pages

- [Example](https://example.com/)
- [A \\[b\\]](https://example.com/a_%28b%29.html): About a.
- [C](https://example.com/c.html)

## Posts

- [New](https://example.com/posts/new.html)
- [Old](https://example.com/posts/old.html)

<!-- Generated by the Lanyon sitemap plugin -->
""")


if __name__ == "__main__":
    unittest.main()
