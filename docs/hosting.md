# Hosting norapi.no

norapi.no runs on Railway as one service: the generated site plus the MCP server at `/mcp`,
served by `norapi serve` from the `Dockerfile` in the repository root. ADR-0004 says why.

## What is set up on Railway

- Project `norapi`, environment `production`, one service `norapi`.
- Source: the GitHub repository `r33hab/norapi`, branch `main`. Every push to `main` that
  touches `src/`, `site/`, `registry/`, `pyproject.toml`, `uv.lock` or `Dockerfile` builds and
  deploys, the weekly harvest commit included.
- Builder: the `Dockerfile`. It installs the locked dependencies, generates the site for
  `https://norapi.no/` and builds the search index the MCP tools read.
- Variables: `PORT=8000`, `NORAPI_CANONICAL_HOST=norapi.no` (www.norapi.no is sent on to it).
- Health check: `GET /healthz`, 60 s timeout. Restart on failure, at most 5 times.
- Region: EU West (Amsterdam), one replica.
- Domains: `norapi.no` and `www.norapi.no` on port 8000, plus the generated
  `norapi-production.up.railway.app`.

These settings live in Railway, not in the repository: Railway no longer reads `railway.json`
for new services, and its replacement (`.railway/railway.ts`) needs a Node SDK in this Python
repository. If that changes, `railway config pull` imports the settings above into code.

## DNS for norapi.no

Railway shows the records under the service, Settings, Networking, and
`railway domain status norapi.no` prints them. They are:

| Type | Name | Value |
|---|---|---|
| ALIAS (Domeneshop; or a flattened CNAME) | `norapi.no` (apex, `@`) | `861aqmms.up.railway.app` |
| TXT | `_railway-verify` | `railway-verify=77d84d2c…` (full value from Railway) |
| CNAME | `www` | `06vqef63.up.railway.app` |
| TXT | `_railway-verify.www` | `railway-verify=66aff95f…` (full value from Railway) |

A plain CNAME is not allowed on the apex. The DNS provider has to flatten it (Cloudflare does
this automatically) or offer ALIAS/ANAME. If the registrar's DNS cannot, move the nameservers to
Cloudflare (free) and add the records there. With Cloudflare, either leave the records
DNS-only (grey cloud), or set SSL/TLS to Full, not Full (strict).

Railway issues the TLS certificates by itself once the records resolve, usually within an
hour.

## GitHub Pages stays as a mirror

r33hab.github.io/norapi keeps the full site, rebuilt on every push to `main` by
`.github/workflows/pages.yml`, for everyone who already uses that address. Its links stay on
github.io, but every page's canonical link, `og:url`, structured data and the sitemap name the
same page on norapi.no (`norapi site --canonical-url`). Search engines then treat norapi.no as
the original and the mirror as a copy, and rank one site instead of splitting between two.

## Search engines

Once https://norapi.no/ answers with a valid certificate:

1. Google Search Console, https://search.google.com/search-console: add a **Domain** property
   for `norapi.no`. It asks for a TXT record on `@`; add it at Domeneshop (DNS zone for
   norapi.no) and press Verify. A domain property covers https, http and www at once.
2. In Search Console, Sitemaps: submit `https://norapi.no/sitemap.xml`.
3. In Search Console, URL inspection: request indexing for `https://norapi.no/` and
   `https://norapi.no/en/`, so the two landing pages are crawled first.
4. Bing Webmaster Tools, https://www.bing.com/webmasters: sign in and choose "Import from
   Google Search Console". It copies the verified site and the sitemap. Bing's index also feeds
   DuckDuckGo and Ecosia, and the web search of several AI assistants.
5. If r33hab.github.io/norapi is already in Search Console as a property, leave it. Its pages
   now point to norapi.no, and it shows when Google has moved them over.

## Day to day

- Logs: `railway logs --service norapi` (deploy) or `railway logs --service norapi --build`.
- Redeploy without a code change: `railway service redeploy --service norapi`.
- Run the hosted setup locally: `make serve-app`, then open http://127.0.0.1:8000/ and point an
  MCP client at http://127.0.0.1:8000/mcp.
