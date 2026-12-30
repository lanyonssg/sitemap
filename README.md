# sitemap

A [Lanyon](https://github.com/lanyonssg/lanyon) plugin that lists your site's
pages for search engines and AI tools. Add it to your site's `_config.yml`:

```yaml
url: https://example.com

plugins:
  - https://github.com/lanyonssg/sitemap.git
```

`url` is required, because a sitemap needs full addresses. If the site is in a
subfolder of its domain, set `baseurl` too.

That gives you:

- `/sitemap.xml`, for search engines. Past 50,000 pages it is split into
  several files.
- `/llms.txt`, for AI tools: a Markdown list of your pages with their titles
  and descriptions, in the format of [llmstxt.org](https://llmstxt.org).
- A `Sitemap:` line in `robots.txt`, which is how crawlers find the sitemap.
  The file is made if you don't have one.

## What is listed

Every HTML page, in and out of collections, except:

- error pages, such as `404.html`;
- pages with a `noindex` robots tag;
- pages whose canonical link points to another page;
- pages that redirect with a `refresh` tag.

These are read from the finished pages, so it doesn't matter whether a tag
comes from the page or its layout. The build prints how many pages were left
out, and why.

`/docs/index.html` is listed as `/docs/`. If a page has a canonical link to
itself, its address is listed the way that link writes it.

A plain HTML file without front matter isn't a page to Lanyon. To list it, add
an empty front matter block, or name it in `urls`.

### Dates

`lastmod` comes from the first of these that is in the page's front matter:
`last_modified_at`, `lastmod`, `updated`, `date`. A page with none of them gets
no `lastmod`, and neither does one with a date in the future: search engines
stop trusting a site's dates if they are wrong. File dates aren't used, as they
change with every `git clone`.

## Settings

All of them are optional. These are the defaults:

```yaml
sitemap:
  paths:
    - /sitemap.xml
    - /llms.txt
  robots: true
  include: []
  exclude: []
  urls: []
  max_urls: 50000
  page_path: /sitemap-{n}.xml
  lastmod: [last_modified_at, lastmod, updated, date]
  strip_index: true
  strip_extension: false
```

| Setting | Meaning |
| --- | --- |
| `paths` | The files to write, and only those. For one file, `path: /sitemap.xml` works too. |
| `robots` | Whether to add the XML sitemaps to `robots.txt`. |
| `include` | List only what matches these patterns. Empty means everything. |
| `exclude` | Leave out what matches these patterns, even if it is in `include`. |
| `urls` | Extra addresses to list, such as a PDF. |
| `max_urls` | The most addresses in one XML file, up to 50,000. |
| `page_path` | The names of the files when there are several. `{n}` is the number. The default is made from the sitemap's own path. |
| `lastmod` | The front matter keys to take the date from, or `false` for no dates. |
| `changefreq`, `priority` | Values for every page. Not set by default, as Google ignores both. |
| `strip_index` | List `/docs/index.html` as `/docs/`. |
| `strip_extension` | List `/about.html` as `/about`. Only for web servers that serve it there. |
| `title`, `description` | The heading and summary of `llms.txt`. The defaults are the site's `title` or `name`, and its `description`. |
| `format` | `xml` or `llms`. Only needed if a path doesn't end in `.xml`, `.txt` or `.md`. |

`sitemap: false` turns the plugin off. A misspelled or invalid setting is
reported in the build, and no sitemap is written until it's fixed.

### Include and exclude

Patterns work as in Lanyon's own `exclude` setting:

```yaml
sitemap:
  exclude:
    - drafts          # any file or folder with this name
    - "*.php"         # any name that matches (the quotes are needed)
    - ./about.md      # only the one at the top of the site
    - docs/internal/  # this folder
    - "docs/**/old-*" # ** is any number of folders
```

A pattern can match a page's source file (`docs/setup.md`) or the file it is
written to (`docs/setup.html`).

### Several sitemaps

Each item in `paths` can have its own settings. The ones outside `paths` are
the defaults for all of them:

```yaml
sitemap:
  exclude: [drafts]
  paths:
    - path: /sitemap.xml
      exclude: [drafts, posts]
    - path: /sitemap-posts.xml
      include: [posts]
    - path: /llms.txt
      exclude: [drafts, archive]
```

An item's `exclude` replaces the default one; it doesn't add to it.

### Splitting into pages

With more than `max_urls` addresses (or 50 MB), `/sitemap.xml` becomes an index
of `/sitemap-1.xml`, `/sitemap-2.xml` and so on. Search engines only need the
index. `llms.txt` has no such format, so it is always one file: use `include`
and `exclude` to keep it short.

### Extra addresses

```yaml
sitemap:
  urls:
    - /files/manual.pdf
    - url: /app/
      title: The app
      description: Try it in your browser
      lastmod: 2026-12-29
```

### One page

In a page's front matter:

```yaml
sitemap: false     # leave it out
```

```yaml
sitemap: true      # list it, even if it is an error page or has noindex
```

```yaml
sitemap:           # list it, with its own values
  lastmod: 2026-12-29
  changefreq: monthly
  priority: 0.8
```

`include` and `exclude` still apply. For a whole collection, put the same under
the collection in `_config.yml`.

## Files you already have

- If the site has its own `sitemap.xml` or `llms.txt`, the plugin leaves it
  alone and says so.
- Your own `robots.txt` is kept, and the `Sitemap:` line is added at the end.
- With a `baseurl`, `robots.txt` isn't touched, because crawlers only read the
  one at the top of the domain. Add the `Sitemap:` line there, or submit the
  sitemap in Google Search Console and Bing Webmaster Tools.
- After you change `paths`, delete the old files from your build folder.

## Tests

```
python3 -m unittest discover tests
```
