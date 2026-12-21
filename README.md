<p align="center">
  <a href="https://norapi.no/"><img src="site/assets/og.png" alt="norapi: norske offentlige API-er, samlet og søkbare" width="760"></a>
</p>

<h1 align="center">norapi</h1>

<p align="center">
  Søkbart register over norske offentlige API-er, for utviklere og KI-agenter.<br>
  <sub>A searchable registry of Norwegian public APIs, for developers and AI agents.</sub>
</p>

<p align="center">
  <a href="https://norapi.no/"><img alt="Live site" src="https://img.shields.io/badge/live-norapi.no-1d5fd6"></a>
  <a href="https://norapi.no/registry.json"><img alt="APIs in the registry" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fnorapi.no%2Fstats.json&query=%24.apis&label=API-er&color=1d5fd6"></a>
  <a href="https://norapi.no/operations.json"><img alt="Operations indexed" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fnorapi.no%2Foperations.json&query=%24.count&label=endepunkter&color=1d5fd6"></a>
  <a href="https://github.com/r33hab/norapi/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/r33hab/norapi/ci.yml?label=ci"></a>
  <a href="https://github.com/r33hab/norapi/actions/workflows/harvest.yml"><img alt="Weekly harvest" src="https://img.shields.io/github/actions/workflow/status/r33hab/norapi/harvest.yml?label=weekly%20harvest"></a>
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/licence-MIT-24282f"></a>
</p>

<p align="center">
  <a href="https://norapi.no/"><b>Søk på nettsiden</b></a> ·
  <a href="https://norapi.no/llms.txt">llms.txt</a> ·
  <a href="https://norapi.no/registry.json">registry.json</a> ·
  <a href="https://norapi.no/bidra/">Bidra</a> ·
  <a href="CONTRIBUTING.md">Contributing</a>
</p>

> **Status: under active development.** Everything described here works and is deployed, but
> the project is days old. Entry ids and the JSON shape may still change, and the curated list
> wants to grow. If you know a Norwegian API that is missing, [suggest it](https://github.com/r33hab/norapi/issues/new?template=nytt-api.yml).

<p align="center">
  <a href="https://norapi.no/"><img src="docs/images/site.png" alt="The norapi front page: the search field next to a console replaying a real call to Enhetsregisteret and its answer, and the registry in numbers" width="900"></a>
</p>

## Why

Norway's public sector publishes hundreds of APIs, but finding the right one means knowing
which agency owns it, what it is called internally, whether it needs Maskinporten, and where the
documentation moved to. [Felles datakatalog](https://data.norge.no/data-services) holds the
official metadata; it is written for registries, not for someone with a terminal open.

norapi takes that catalogue, adds hand-curated entries for the APIs people actually reach for,
fetches the OpenAPI documents where they exist, and serves the result four ways.

## Four front doors

| | What you get | How |
|---|---|---|
| **Web** | One page per API with access, auth, formats, docs, a first call that works, and the endpoints from its OpenAPI document. Guide pages (open APIs with no key, Maskinporten, API key, OpenAPI) and an English landing page. Instant search and a ⌘K palette. | [norapi.no](https://norapi.no/) |
| **CLI** | The same search locally, plus operation search across every indexed specification. | `uv run norapi search "kjøretøy"` |
| **MCP** | Five tools for an AI assistant: `search_apis`, `search_operations`, `get_api`, `list_providers`, `list_categories`. Hosted, no install, or run locally over stdio. | `claude mcp add --transport http norapi https://norapi.no/mcp` |
| **llms.txt** | One line per API, ready to paste into a prompt or a system message. | [llms.txt](https://norapi.no/llms.txt) |

## Quick start

```sh
git clone https://github.com/r33hab/norapi && cd norapi
uv sync

uv run norapi search "kjøretøy"                        # full text, Norwegian or English
uv run norapi search "weather" --access open --auth none
uv run norapi ops "vegobjekter"                        # endpoints: method + path + summary
uv run norapi show brreg-enhetsregisteret              # everything, including a quick_start call
```

```
brreg-enhetsregisteret
  Enhetsregisteret API  [Brønnøysundregistrene]  (open; auth: none; JSON)
  Oppslag og søk i alle norske enheter og underenheter: organisasjonsnummer, navn, …
  https://data.brreg.no/enhetsregisteret/api/docs/index.html
```

The committed `registry/` files are used as is. To refresh them from the sources:

```sh
uv run norapi harvest                # Felles datakatalog + Geonorge access -> data/raw/fdk/ (a minute or two)
uv run norapi build                  # curated + harvested (+ cached specs) -> registry/
uv run norapi enrich                 # OpenAPI documents -> specs.json + operations.json
uv run norapi check --curated-only   # probe docs, spec and endpoint URLs, record the verdicts
uv run norapi samples                # run the front page's five example calls, keep the answers -> samples.json
uv run norapi readme-stats           # the counts in the table under "What is inside"
uv run norapi site --out _site       # the static site
```

A GitHub Actions workflow does the same every Monday and commits the result.

## For AI assistants

The MCP server is hosted at `https://norapi.no/mcp` (streamable HTTP, no key, read-only):

```sh
claude mcp add --transport http norapi https://norapi.no/mcp
```

Other MCP clients take the same URL. To run it locally over stdio instead, from a clone:

```sh
claude mcp add norapi -- uv run --directory /path/to/norapi norapi-mcp
```

`norapi serve` runs the hosted setup on your own machine: the generated site plus `/mcp`
(`make serve-app`). The tools only read the registry; they never call the APIs they describe.

[![norapi MCP server](https://glama.ai/mcp/servers/r33hab/norapi/badges/card.svg)](https://glama.ai/mcp/servers/r33hab/norapi)

norapi is listed on [Glama](https://glama.ai/mcp/servers/r33hab/norapi), where you can browse the
tools, see the server's quality score and try it in the browser with the
[MCP Inspector](https://glama.ai/mcp/inspector) before adding it. It is also in the
[official MCP Registry](https://registry.modelcontextprotocol.io) as `io.github.r33hab/norapi`;
`server.json` is the entry it was published from.

## What is inside

<!-- stats:start -->
| Source | Entries | Notes |
|---|---|---|
| Felles datakatalog (Digdir) | 1 110 | Everything agencies have registered as a data service, with endpoints, specs, licences and keywords pulled over SPARQL. 91 of them also have a curated entry, and 11 more are kept after leaving the catalogue |
| Curated YAML in `registry/curated/` | 3 005 | Brønnøysundregistrene, SSB, Entur, MET, Kartverket, Nav, Skatteetaten, Digdir, Altinn, Vegvesen, Norges Bank, Stortinget, NVE, Udir, FHI, Helsedirektoratet, Lovdata, Elhub, Sikt, NDLA, Nasjonalmuseet, Norid, bank and payment APIs (SpareBank 1, Vipps MobilePay, BankID, open banking aggregators), Tolletaten, Fiskeridirektoratet, Finanstilsynet, Vinmonopolet, Luftfartstilsynet, county and municipal map servers and more, each with access, auth, formats, docs and a `quick_start` that was run before it was committed |
| OpenAPI documents | 572 APIs, 14 427 operations | Resolved behind `spec_url`, Swagger UI pages, springdoc configs and the catalogue's other description links; the Petstore sample that unconfigured Swagger UIs ship is filtered out |
| Auth from an anonymous call | 760 harvested entries | Felles datakatalog has no auth field; `norapi probe-auth` sets `none` where one anonymous call returns the service's own content (`registry/auth-review.yaml`). 296 harvested entries still say `unknown` |

4 035 APIs from 1 393 providers in all, 2 993 of them open with no key. Counted from the registry of 2026-12-21 by `norapi readme-stats`.
<!-- stats:end -->

Every curated entry is link-checked (`ok`, `answers`, `missing`) and the verdict is shown on its page.

## How it is built

```
registry/curated/*.yaml ──┐                 registry/registry.json ─┬─▶ norapi search / ops  (CLI)
data.norge.no ─▶ harvest ─┼─▶ norapi build ─▶ registry/llms.txt     ├─▶ norapi-mcp           (AI agents)
OpenAPI docs ──▶ enrich ──┘                 registry/operations.json└─▶ norapi site ─▶ _site/ (web)
```

- **Harvest** reads Felles datakatalog through its search API (the list) and SPARQL endpoint (the fields the list leaves out), joined on the data service URI.
- **Access** comes from the service's own access rights in the catalogue; when those are blank (most map services), from Geonorge's kartkatalog record for the service, then from the access rights of the datasets it serves (the strictest wins, and a disagreement between Geonorge and the datasets takes the strictest value). What none of them answer is checked by hand and recorded with the reason in `registry/access-review.yaml`. Each entry's `source.access_from` says which one decided, and the site shows it. Placeholder links the catalogue holds (`example.com`) are dropped, and services a manual check found gone are left out through `registry/retired.yaml`.
- **Curate** merges hand-written YAML on top: curated fields win, harvested fields fill gaps, matched by catalogue URI or identical endpoint.
- **Enrich** fetches OpenAPI and Swagger documents, including the ones hidden behind a Swagger UI page, and indexes every operation.
- **Build** writes `registry.json` (the product), `llms.txt`, and an SQLite FTS5 index that is rebuilt on demand.
- **Site** pre-renders one page per API, provider and category, with sitemap, canonical and Open Graph tags, JSON-LD and a custom 404.

All outbound fetches go through a guard that only talks to public hosts, pins the resolved address, validates every redirect hop and caps body sizes. Design decisions are in [`docs/adr/`](docs/adr/).

## Entry shape

| Field | Meaning |
|---|---|
| `id` | stable slug, `provider-title` |
| `title`, `title_en`, `summary`, `description` | what the API is; `summary` is one line for search results and models |
| `provider` | name, orgnr, sector (`stat`, `kommune`, `fylke`, `statlig-selskap`, `privat`) |
| `access` | `open`, `restricted`, `non-public`, `unknown` |
| `auth` | `none`, `api-key`, `maskinporten`, `id-porten`, `oauth2`, `unknown` |
| `formats`, `endpoints`, `spec_url`, `docs_url`, `license`, `keywords` | the links and facts you need to start |
| `category`, `tags`, `quick_start`, `probe_url` | curated only; `probe_url` is a call that answers anonymously, used by the link checker |
| `caveats` | curated only; restrictions to respect before relying on the API (terms, undocumented or unstable interface, login for parts of it), shown as «Forbehold» on the site, in `llms.txt` and in MCP results |
| `spec` | OpenAPI summary from `norapi enrich`; the operations themselves are in `operations.json` |
| `source` | `fdk`, `curated` or `curated+fdk`, with the catalogue URI and harvest time; `access_from` says where `access` came from (`fdk`, `geonorge`, `fdk-dataset`, `conflict`, `review`) |
| `checks` | last link-check verdict per URL |

## Contribute

There are more open Norwegian APIs than this registry knows about. Three ways in:

1. **No code:** [suggest an API](https://github.com/r33hab/norapi/issues/new?template=nytt-api.yml) or [report a mistake](https://github.com/r33hab/norapi/issues/new?template=feil-i-oppforing.yml). Every page on the site has a link that pre-fills the form.
2. **A pull request:** add a file in `registry/curated/`, run `uv run norapi build && uv run norapi check --curated-only && uv run pytest -q`, and open the PR. The quality bar is in [CONTRIBUTING.md](CONTRIBUTING.md).
3. **Register it at [data.norge.no](https://data.norge.no/data-services)** if you are the provider; the weekly harvest picks it up from there.

## Layout

```
src/norapi/
  harvest/fdk.py     Felles datakatalog: search API + SPARQL, raw snapshot to data/raw/
  harvest/geonorge.py  kartkatalog access fields for services the catalogue leaves blank
  curated.py         registry/curated/*.yaml and the merge rules
  enrich.py          OpenAPI resolution and operation extraction
  netguard.py        public-host guard, address pinning, capped bodies
  build.py           registry.json, llms.txt, FTS5 index
  search.py          ranked search with filters, operation search
  check.py           link checker
  samples.py         the front page's example calls: run once a week, trimmed for display
  site.py            static site generator
  cli.py / mcp_server.py
registry/            curated YAML, access-review.yaml, retired.yaml, registry.json, llms.txt, specs.json, operations.json, samples.json
site/assets/         design tokens, stylesheet, self-hosted fonts (Geist, OFL), client-side search and console, Open Graph image
tests/               unit tests on recorded fixtures, no network
docs/adr/            decisions
```

## Roadmap

- More curated entries, and English summaries for all of them.
- Harvest more of Geonorge's kartkatalog (licences, descriptions) for richer geodata entries.
- Weekly link checks for every entry, published on the site.
- Semantic search next to FTS5 once the registry outgrows keyword matching.

## Data sources and terms

Harvested metadata comes from Felles datakatalog, operated by Digitaliseringsdirektoratet, with access
constraints for map services from Geonorge's kartkatalog (Kartverket);
each entry links back to its catalogue page. The registry holds descriptions and links, not the
APIs' data. Every API has its own terms and licence, and the registry only reports what the
catalogue or the curator wrote down. Nothing is scraped from agency websites
([ADR-0001](docs/adr/0001-catalogues-and-curation-not-scraping.md)).

## Licence

Code and curated descriptions: MIT. Harvested metadata: see Felles datakatalog.
