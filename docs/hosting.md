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
| CNAME (flattened, or ALIAS/ANAME) | `norapi.no` (apex, `@`) | `861aqmms.up.railway.app` |
| TXT | `_railway-verify` | `railway-verify=77d84d2c…` (full value from Railway) |
| CNAME | `www` | `06vqef63.up.railway.app` |
| TXT | `_railway-verify.www` | `railway-verify=66aff95f…` (full value from Railway) |

A plain CNAME is not allowed on the apex. The DNS provider has to flatten it (Cloudflare does
this automatically) or offer ALIAS/ANAME. If the registrar's DNS cannot, move the nameservers to
Cloudflare (free) and add the records there. With Cloudflare, either leave the records
DNS-only (grey cloud), or set SSL/TLS to Full, not Full (strict).

Railway issues the TLS certificates by itself once the records resolve, usually within an
hour.

## Moving off GitHub Pages

The Pages workflow keeps publishing the full site at r33hab.github.io/norapi until the
repository variable `NORAPI_MOVED` is `true`. Then it publishes a forwarding site instead:
every page there points to the same path on norapi.no (canonical link and instant refresh),
other paths are forwarded by its 404 page, and the data files (`registry.json`, `llms.txt`)
stay, so scripts that fetch them keep working.

1. Check that `https://norapi.no/` and `https://www.norapi.no/` answer with a valid certificate.
2. Set the variable: `gh variable set NORAPI_MOVED --body true --repo r33hab/norapi`.
3. Run the workflow: `gh workflow run pages.yml --repo r33hab/norapi`.
4. Add `https://norapi.no/` as a property in Google Search Console and submit
   `https://norapi.no/sitemap.xml`.

## Day to day

- Logs: `railway logs --service norapi` (deploy) or `railway logs --service norapi --build`.
- Redeploy without a code change: `railway service redeploy --service norapi`.
- Run the hosted setup locally: `make serve-app`, then open http://127.0.0.1:8000/ and point an
  MCP client at http://127.0.0.1:8000/mcp.
