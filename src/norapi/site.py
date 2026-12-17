"""Static site generator: one page per API, provider and category, plus index, bidra, personvern, 404.

Everything is pre-rendered HTML so crawlers and language models see content without JavaScript;
the search on the index page and the ⌘K palette are progressive enhancements over
`search-index.json` and `ops-index.json`. The front page console replays real calls captured by
`norapi samples` (registry/samples.json). Design decisions live in site/assets/tokens.css and
style.css (direction, type, colour and motion notes at the top of each).
"""

from __future__ import annotations

import html
import json
import re
import shutil
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from norapi import __version__
from norapi.model import CATEGORIES, slugify
from norapi.stats import registry_stats

ASSETS = Path(__file__).resolve().parents[2] / "site" / "assets"
REPO = "https://github.com/r33hab/norapi"
# The Norwegian front page and the English landing page are one page in two languages.
LANDING_ALTERNATES = {"nb": "", "en": "en/", "x-default": ""}
ISSUES = f"{REPO}/issues/new"

ACCESS_LABEL = {
    "open": "Åpen",
    "restricted": "Begrenset",
    "non-public": "Ikke offentlig",
    "unknown": "Tilgang ukjent",
}
AUTH_LABEL = {
    "none": "Ingen autentisering",
    "api-key": "API-nøkkel",
    "maskinporten": "Maskinporten",
    "id-porten": "ID-porten",
    "oauth2": "OAuth2",
    "unknown": "Autentisering ukjent",
}
SECTOR_LABEL = {
    "stat": "Statlig",
    "kommune": "Kommunal",
    "fylke": "Fylkeskommunal",
    "statlig-selskap": "Statlig selskap",
    "privat": "Privat",
}
# For the meta description of an API page: the facts a searcher filters on, in one clause.
ACCESS_DESC = {
    "open": "Åpen tilgang",
    "restricted": "Begrenset tilgang",
    "non-public": "Ikke offentlig",
}
AUTH_DESC = {
    "none": "ingen autentisering",
    "api-key": "API-nøkkel",
    "maskinporten": "Maskinporten",
    "id-porten": "ID-porten",
    "oauth2": "OAuth2",
}
CATEGORY_EN = {
    "bedrift-og-organisasjon": "Companies, organisations and registers",
    "statistikk": "Statistics",
    "transport-og-samferdsel": "Transport, roads and public transit",
    "vaer-og-klima": "Weather, climate and ocean",
    "kart-og-geodata": "Maps, addresses and geodata",
    "arbeid-og-velferd": "Work, welfare and health",
    "skatt-og-avgift": "Tax, duties and the economy",
    "offentlig-forvaltning": "Public administration and transparency",
    "natur-og-miljo": "Nature, environment and energy",
    "kultur-og-kunnskap": "Culture, libraries and knowledge",
    "finans": "Finance and currency",
    "politikk-og-valg": "Politics and elections",
    "identitet-og-tilgang": "Identity, login and access",
    "annet": "Other",
}
# Landing pages for the questions people search with; linked from the footer of every page.
GUIDES: tuple[dict[str, str], ...] = (
    {"slug": "apier-uten-nokkel", "short": "API-er uten nøkkel"},
    {"slug": "maskinporten", "short": "Maskinporten"},
    {"slug": "api-nokkel", "short": "API-nøkkel"},
    {"slug": "openapi", "short": "OpenAPI"},
)
GUIDE_FOR_AUTH = {"maskinporten": "maskinporten", "api-key": "api-nokkel"}
_API_WORD = re.compile(r"\bAPI", re.IGNORECASE)
FONT_FILES = ("assets/fonts/geist.woff2", "assets/fonts/geist-mono.woff2")
# Runs before first paint: marks JS, applies a saved theme, so neither flashes.
HEAD_SCRIPT = (
    "<script>(function(d){d.classList.add('js');try{var t=localStorage.getItem('norapi-theme');"
    "if(t==='dark'||t==='light')d.dataset.theme=t}catch(e){}})(document.documentElement)</script>"
)
THEME_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" aria-hidden="true">'
    '<circle cx="12" cy="12" r="8"/><path d="M12 4a8 8 0 0 1 0 16z" fill="currentColor" stroke="none"/></svg>'
)
PAUSE_ICON = (
    '<svg class="i-pause" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
    '<rect x="7" y="6" width="3.5" height="12" rx="1"/><rect x="13.5" y="6" width="3.5" height="12" rx="1"/></svg>'
    '<svg class="i-play" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">'
    '<path d="M8 6.5v11a1 1 0 0 0 1.5.86l9-5.5a1 1 0 0 0 0-1.72l-9-5.5A1 1 0 0 0 8 6.5z"/></svg>'
)
SEARCH_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
    'stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/>'
    '<path d="m20 20-3.5-3.5"/></svg>'
)


def e(value: Any) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def nb_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")


class Site:
    def __init__(
        self,
        registry: dict[str, Any],
        operations: list[dict[str, Any]],
        base_url: str,
        samples: list[dict[str, Any]] | None = None,
        canonical_url: str | None = None,
    ):
        self.base = base_url if base_url.endswith("/") else base_url + "/"
        # Where search engines should index the page; differs from base on a mirror.
        canonical_url = canonical_url or self.base
        self.canonical = canonical_url if canonical_url.endswith("/") else canonical_url + "/"
        self.registry = registry
        self.apis: list[dict[str, Any]] = registry["apis"]
        self.by_id = {a["id"]: a for a in self.apis}
        self.generated = registry["generated_at"][:10]
        self.ops_by_api: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for op in operations:
            self.ops_by_api[op["api_id"]].append(op)
        self.providers: dict[str, dict[str, Any]] = {}
        for api in self.apis:
            slug = slugify(api["provider"]["name"], 50)
            api["_provider_slug"] = slug
            bucket = self.providers.setdefault(
                slug,
                {
                    "slug": slug,
                    "name": api["provider"]["name"],
                    "orgnr": None,
                    "sector": None,
                    "apis": [],
                },
            )
            bucket["apis"].append(api)
            bucket["orgnr"] = bucket["orgnr"] or api["provider"].get("orgnr")
            bucket["sector"] = bucket["sector"] or api["provider"].get("sector")
        self.curated = [a for a in self.apis if a["source"]["kind"] != "fdk"]
        self.op_count = len(operations)
        self.spec_api_count = sum(1 for api_id in self.ops_by_api if api_id in self.by_id)
        self._guides: dict[str, dict[str, Any]] = {}
        # only calls that still match an entry, and only answers that came back 2xx
        self.samples = [
            s
            for s in samples or []
            if s.get("id") in self.by_id and 200 <= s.get("status", 0) < 300
        ]
        self.samples_by_id = {s["id"]: s for s in self.samples}
        checked = [a for a in self.curated if a.get("checks")]
        self.check_total = len(checked)
        self.check_ok = sum(1 for a in checked if _answers(a["checks"]))
        self.checked_at = max((a["checks"].get("checked_at", "") for a in checked), default="")[:10]

    # ----- shared chrome -----
    def url(self, path: str = "") -> str:
        return self.base + path.lstrip("/")

    def curl(self, path: str = "") -> str:
        """Canonical URL: for <link rel=canonical>, og:url, structured data and the sitemap."""
        return self.canonical + path.lstrip("/")

    def layout(
        self,
        *,
        title: str,
        description: str,
        path: str,
        body: str,
        jsonld: list[dict[str, Any]] | None = None,
        current: str | None = None,
        og_type: str = "website",
        lang: str = "nb",
        alternates: dict[str, str] | None = None,
    ) -> str:
        canonical = self.curl(path)
        # Language versions of the same page (hreflang code -> path), named in both directions.
        hreflang = "".join(
            f'<link rel="alternate" hreflang="{code}" href="{e(self.curl(alt))}">'
            for code, alt in (alternates or {}).items()
        )
        full_title = (
            f"{title} · norapi"
            if title != "norapi"
            else "Norske API-er: offentlige og åpne API-er i Norge · norapi"
        )
        ld = "".join(
            f'<script type="application/ld+json">{_jsonld(d)}</script>' for d in jsonld or []
        )

        def nav_link(href: str, label: str, key: str, secondary: bool = False) -> str:
            current_attr = ' aria-current="page"' if current == key else ""
            secondary_attr = " data-secondary" if secondary else ""
            return f'<a href="{self.url(href)}"{current_attr}{secondary_attr}>{label}</a>'

        return f"""<!doctype html>
<html lang="{lang}" data-root="{e(self.base)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">{hreflang}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="norapi">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{self.curl("assets/og.png")}">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="norapi: søkbart register over norske offentlige API-er">
<meta property="og:locale" content="{"en_GB" if lang == "en" else "nb_NO"}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f7f5f0" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0a09" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{self.url("favicon.ico")}" sizes="48x48">
<link rel="icon" href="{self.url("assets/favicon.svg")}" type="image/svg+xml">
<link rel="apple-touch-icon" href="{self.url("assets/apple-touch-icon.png")}">
<link rel="manifest" href="{self.url("manifest.webmanifest")}">
{
            "".join(
                f'<link rel="preload" href="{self.url(f)}" as="font" type="font/woff2" crossorigin>'
                for f in FONT_FILES
            )
        }
{HEAD_SCRIPT}
<link rel="stylesheet" href="{self.url("assets/style.css")}">
{ld}
</head>
<body>
<a class="skip" href="#main">Hopp til innholdet</a>
<header class="nav"><div class="wrap nav__inner">
  <a class="wordmark" href="{
            self.url()
        }" aria-label="norapi, til forsiden"><span class="wordmark__mark" aria-hidden="true"></span>norapi</a>
  <nav class="nav__links" aria-label="Hovedmeny">
    {nav_link("", "API-er", "index")}
    {nav_link("leverandorer/", "Leverandører", "providers", True)}
    {nav_link("bidra/", "Bidra", "bidra")}
  </nav>
  <button class="searchpill" type="button" data-cmdk-open aria-keyshortcuts="Meta+K Control+K">
    {SEARCH_ICON}<span class="searchpill__text">Søk etter API …</span>
    <span class="searchpill__kbd" aria-hidden="true"><kbd>⌘</kbd><kbd>K</kbd></span>
  </button>
  <a class="btn btn--quiet nav__github" href="{REPO}">GitHub</a>
  <button class="iconbtn" type="button" data-theme-toggle aria-pressed="false" aria-label="Mørkt tema">{
            THEME_ICON
        }</button>
</div></header>
<dialog class="cmdk" id="cmdk" aria-label="Søk i registeret">
  <div class="cmdk__field">{SEARCH_ICON}<label class="visually-hidden" for="cmdk-input">Søk</label>
    <input id="cmdk-input" type="search" placeholder="API, endepunkt eller leverandør …" autocomplete="off"><kbd>esc</kbd></div>
  <div class="cmdk__results" id="cmdk-results" role="listbox"></div>
  <div class="cmdk__foot"><span><kbd>↑</kbd><kbd>↓</kbd> velg</span><span><kbd>↵</kbd> åpne</span><span><kbd>esc</kbd> lukk</span></div>
</dialog>
{body.replace("<main", '<main id="main"', 1)}
<footer class="foot"><div class="wrap foot__inner">
  <p class="foot__status"><span class="light light--ok" aria-hidden="true"></span>
    <span>norapi {e(__version__)}</span><span>generert {e(self.generated)}</span>{
            f"<span>{self.check_ok} av {self.check_total} håndplukkede svarte ved lenkesjekken {e(self.checked_at)}</span>"
            if self.check_total
            else ""
        }</p>
  <p class="foot-line">
    <a href="{self.url("registry.json")}">registry.json</a>
    <a href="{self.url("llms.txt")}">llms.txt</a>
    <a href="{self.url("operations.json")}">operations.json</a>
    <a href="{REPO}">kildekode (MIT)</a>
    <a href="{self.url("personvern/")}">personvern</a>
    <span>metadata fra <a href="https://data.norge.no/data-services">data.norge.no</a>, hvert API har egne vilkår</span>
  </p>
  <p class="foot-line"><span>Guider:</span>{
            "".join(
                f'<a href="{self.url("guide/" + g["slug"] + "/")}">{e(g["short"])}</a>'
                for g in GUIDES
            )
        }<a href="{self.url("en/")}" hreflang="en" lang="en">In English</a></p>
</div></footer>
<script src="{self.url("assets/app.js")}" defer></script>
</body>
</html>
"""

    # ----- fragments -----
    def badges_html(self, api: dict[str, Any], limit_formats: int = 3) -> str:
        parts = [
            f'<span class="badge badge--{e(api["access"])}">{e(ACCESS_LABEL[api["access"]])}</span>'
        ]
        if api.get("caveats"):
            parts.append('<span class="badge badge--caveat">Forbehold</span>')
        if api["auth"] != "unknown":
            parts.append(f'<span class="badge badge--plain">{e(AUTH_LABEL[api["auth"]])}</span>')
        for fmt in (api.get("formats") or [])[:limit_formats]:
            parts.append(f'<span class="badge badge--plain">{e(fmt)}</span>')
        ops = len(self.ops_by_api.get(api["id"], []))
        if ops:
            parts.append(
                f'<span class="badge badge--plain">{ops} endepunkt{"" if ops == 1 else "er"}</span>'
            )
        return "".join(parts)

    def row_html(self, api: dict[str, Any], note: str | None = None) -> str:
        tail = (
            f" · {e(note)}"
            if note
            else (" · håndplukket" if api["source"]["kind"] != "fdk" else "")
        )
        return (
            '<li class="row">'
            f'<h3 class="row__title"><a href="{self.url("api/" + api["id"] + "/")}">{e(api["title"])}</a></h3>'
            f'<p class="row__provider">{e(api["provider"]["name"])}{tail}</p>'
            f'<p class="row__summary">{e(api.get("summary") or "")}</p>'
            f'<div class="row__meta">{self.badges_html(api)}</div>'
            "</li>"
        )

    def card_html(self, api: dict[str, Any]) -> str:
        category = CATEGORIES.get(api.get("category") or "", "")
        return (
            '<article class="card">'
            + (f'<p class="card__cat">{e(category)}</p>' if category else "")
            + f'<h3 class="card__title"><a href="{self.url("api/" + api["id"] + "/")}">{e(api["title"])}</a></h3>'
            f'<p class="card__provider">{e(api["provider"]["name"])}</p>'
            f'<p class="card__summary">{e(api.get("summary") or "")}</p>'
            f'<div class="card__badges">{self.badges_html(api, 2)}</div>'
            "</article>"
        )

    def code_figure(self, label: str, code_html: str, *, copy_id: str | None = None) -> str:
        klass = "code"
        button = (
            f'<button class="copy" type="button" data-copy="#{copy_id}">Kopier</button>'
            if copy_id
            else ""
        )
        pre_id = f' id="{copy_id}"' if copy_id else ""
        return (
            f'<figure class="{klass}"><figcaption><span>{e(label)}</span>{button}</figcaption>'
            f'<pre{pre_id} tabindex="0">{code_html}</pre></figure>'
        )

    def breadcrumbs(self, trail: list[tuple[str, str | None]]) -> tuple[str, dict[str, Any]]:
        items = []
        ld_items = []
        for position, (label, href) in enumerate(trail, start=1):
            if href is None:
                items.append(f'<li aria-current="page">{e(label)}</li>')
            else:
                items.append(f'<li><a href="{self.url(href)}">{e(label)}</a></li>')
            entry: dict[str, Any] = {"@type": "ListItem", "position": position, "name": label}
            if href is not None:
                entry["item"] = self.curl(href)
            ld_items.append(entry)
        nav = f'<nav class="crumbs" aria-label="Brødsmuler"><ol>{"".join(items)}</ol></nav>'
        return nav, {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": ld_items,
        }

    def sec_head(self, number: str, title: str, aside: str = "", heading_id: str = "") -> str:
        hid = f' id="{heading_id}"' if heading_id else ""
        return (
            f'<header class="sec-head"><span class="sec-head__n" aria-hidden="true">{number}</span>'
            f"<h2{hid}>{e(title)}</h2>"
            + (f'<div class="sec-head__aside">{aside}</div>' if aside else "")
            + "</header>"
        )

    # ----- captured calls -----
    def sample_status(self, sample: dict[str, Any]) -> str:
        parts = [
            f'<span class="console__code">{sample["status"]} {e(sample.get("reason") or "")}</span>',
            f"<span>{sample['ms']} ms</span>",
        ]
        if sample.get("content_type"):
            parts.append(f"<span>{e(sample['content_type'])}</span>")
        parts.append(f"<span>{e(_bytes(sample.get('bytes', 0)))}</span>")
        return "".join(parts)

    def sample_note(self, sample: dict[str, Any]) -> str:
        note = f"Svar fra det levende API-et, hentet {sample['captured_at'][:10]}"
        return note + (". Forkortet: … viser hva som er utelatt." if sample.get("trimmed") else ".")

    def sample_payload(self, sample: dict[str, Any]) -> dict[str, Any]:
        api = self.by_id[sample["id"]]
        return {
            "id": sample["id"],
            "href": self.url(f"api/{sample['id']}/"),
            "title": api["title"],
            "provider": api["provider"]["name"],
            "label": sample.get("label") or api["title"],
            "command": sample["command"],
            "ms": sample["ms"],
            "status": self.sample_status(sample),
            "note": self.sample_note(sample),
            "lines": [_highlight(line) for line in sample["lines"]],
        }

    def console_html(self) -> str:
        """The front page instrument: one real call and its answer, the others one click away.
        Server-rendered complete with the first call; app.js replays the rest."""
        if not self.samples:
            return ""
        payload = [self.sample_payload(s) for s in self.samples]
        first = payload[0]
        lines = "".join(f'<span class="ln">{line}</span>' for line in first["lines"])
        index = "".join(
            f'<button class="console__tab" type="button" data-c-go="{i}" aria-pressed="{"true" if i == 0 else "false"}">'
            f'<span class="console__tab-n">{i + 1:02d}</span><span class="console__tab-label">{e(p["label"])}</span></button>'
            for i, p in enumerate(payload)
        )
        return f"""<section class="console ticked" aria-labelledby="console-h" data-console data-dynamic>
    <h2 class="visually-hidden" id="console-h">Ekte kall mot API-er i registeret</h2>
    <header class="console__head">
      <p class="console__label"><span class="light light--ok" aria-hidden="true"></span><span>Kall <span data-c-n>01</span>/{len(payload):02d}</span></p>
      <p class="console__api"><a href="{first["href"]}" data-c-link>{e(first["title"])}</a><span data-c-provider>{e(first["provider"])}</span></p>
      <button class="console__toggle" type="button" data-c-toggle aria-pressed="false" hidden>{PAUSE_ICON}<span class="visually-hidden">Pause</span></button>
    </header>
    <div class="console__screen">
      <p class="console__req"><span class="console__prompt" aria-hidden="true">$</span><code data-c-cmd>{e(first["command"])}</code></p>
      <p class="console__status" data-c-status>{first["status"]}</p>
      <pre class="console__resp"><code data-c-resp>{lines}</code></pre>
    </div>
    <p class="console__note" data-c-note>{e(first["note"])}</p>
    <div class="console__index" role="group" aria-label="Velg kall">{index}</div>
    <script type="application/json" id="console-data">{_jsonld({"calls": payload})}</script>
  </section>"""

    def sample_figure(self, api_id: str) -> str:
        sample = self.samples_by_id.get(api_id)
        if not sample:
            return ""
        lines = "".join(f'<span class="ln">{_highlight(line)}</span>' for line in sample["lines"])
        return (
            f'<figure class="code code--resp"><figcaption><span>svar</span>'
            f'<span class="console__status">{self.sample_status(sample)}</span></figcaption>'
            f'<pre tabindex="0"><code>{lines}</code></pre>'
            f'<p class="code__note">{e(self.sample_note(sample))}</p></figure>'
        )

    # ----- pages -----
    def page_index(self) -> str:
        providers_sorted = sorted(
            self.providers.values(), key=lambda p: (-len(p["apis"]), p["name"])
        )
        category_counts: dict[str, int] = defaultdict(int)
        for api in self.apis:
            if api.get("category"):
                category_counts[api["category"]] += 1
        latest = sorted(
            (a for a in self.apis if a["source"]["kind"] == "fdk" and a.get("modified")),
            key=lambda a: a["modified"],
            reverse=True,
        )[:8]
        featured = sorted(self.curated, key=lambda a: (not a.get("quick_start"), a["title"]))[:12]
        tries = ["kjøretøy", "adresse", "værvarsel", "selskap", "stillinger", "kollektiv"]

        facet = lambda key, value, label: (  # noqa: E731
            f'<button class="chip" type="button" data-facet="{key}" data-value="{value}" aria-pressed="false">{label}</button>'
        )
        terminal = self.code_figure(
            "terminal",
            '<span class="cmt">$</span> uv run norapi search <span class="tok">"kjøretøy"</span> --access open\n'
            '<span class="cmt">$</span> uv run norapi ops <span class="tok">"enheter orgnr"</span>\n'
            '<span class="cmt">$</span> claude mcp add --transport http norapi '
            + e(self.url("mcp"))
            + "\n"
            '<span class="cmt">$</span> curl -s ' + e(self.url("llms.txt")) + " | head\n"
            '<span class="ok">200 OK</span> <span class="cmt">· '
            + nb_int(len(self.apis))
            + " API-er, én linje hver</span>",
        )
        open_count = sum(1 for a in self.apis if a["access"] == "open")
        stats = [
            (nb_int(len(self.apis)), "API-er"),
            (str(len(self.curated)), "håndplukket med eksempler"),
            (nb_int(len(self.providers)), "leverandører"),
            (nb_int(self.op_count), "endepunkter indeksert"),
            (nb_int(open_count), "åpne uten avtale"),
        ]
        # thousands grouped by a narrow gap, not a full monospace space
        thin = '<span class="thin"></span>'
        stats_html = "".join(
            f"<div><dt>{label}</dt><dd>{value.replace(' ', thin)}</dd></div>"
            for value, label in stats
        )
        console = self.console_html()

        def bars(rows: list[tuple[str, str, int]]) -> str:
            top = max((n for _, _, n in rows), default=1) or 1
            return "".join(
                f'<li style="--v:{n / top:.3f}"><a href="{href}">{e(label)}</a>'
                f'<span class="bar" aria-hidden="true"></span><span class="n">{n}</span></li>'
                for href, label, n in rows
            )

        categories = [
            (self.url("kategori/" + key + "/"), label, category_counts[key])
            for key, label in CATEGORIES.items()
            if category_counts.get(key)
        ]
        top_providers = [
            (self.url("leverandor/" + p["slug"] + "/"), p["name"], len(p["apis"]))
            for p in providers_sorted[:12]
        ]
        body = f"""
<main>
<section class="wrap hero{" hero--console" if console else ""}" id="hero" aria-labelledby="hero-h">
  <div class="hero__lead">
    <p class="eyebrow"><span class="eyebrow__n">01</span><span>API-oversikt: norske offentlige API-er</span></p>
    <h1 id="hero-h">Norske offentlige API-er, samlet og søkbare.</h1>
    <p class="lede">{nb_int(len(self.apis))} API-er fra Felles datakatalog og {
            len(self.curated)
        } håndplukkede med
      eksempler som kan kjøres. For utviklere i nettleseren, for KI-agenter gjennom MCP og <code>llms.txt</code>.</p>
    <form class="search" id="search-form" role="search" action="{self.url()}">
      <label for="q">Søk etter API<span class="search__hint" aria-hidden="true">eller trykk <kbd>/</kbd></span></label>
      <div class="search__row">{
            SEARCH_ICON
        }<input id="q" name="q" type="search" placeholder="kjøretøy, adresse, værvarsel …" autocomplete="off" spellcheck="false">
      <button class="btn btn--primary" type="submit">Søk</button></div>
      <p class="search__status" id="search-status" aria-live="polite"></p>
    </form>
    <p class="try"><span class="try__label">Prøv</span> {
            " ".join(f'<a href="{self.url()}?q={e(t)}" data-try="{e(t)}">{e(t)}</a>' for t in tries)
        }</p>
  </div>
  {console}
</section>

<section class="wrap spec" id="spec" aria-label="Registeret i tall">
  <dl class="spec__grid">{stats_html}</dl>
  <p class="spec__foot">Generert <time datetime="{e(self.generated)}">{
            e(self.generated)
        }</time> · <a href="{self.url("registry.json")}">registry.json</a> · <a href="{
            self.url("llms.txt")
        }">llms.txt</a> · <a href="{self.url("operations.json")}">operations.json</a></p>
</section>

<section class="wrap results" id="results" hidden>
  <div class="facets" aria-label="Filtre">
    {facet("access", "open", "Åpen")}{facet("access", "restricted", "Begrenset")}{
            facet("access", "unknown", "Tilgang ukjent")
        }
    {facet("auth", "none", "Ingen auth")}{facet("auth", "api-key", "API-nøkkel")}{
            facet("auth", "maskinporten", "Maskinporten")
        }
    {facet("source", "curated", "Håndplukket")}
  </div>
  <ol class="list" id="result-list"></ol>
  <p class="empty" id="empty" hidden>Ingen API-er matcher. Prøv et kortere ord, et engelsk ord, eller
    <a class="link" href="{self.url("bidra/")}">foreslå et API som mangler →</a></p>
  <button class="btn more" id="more" type="button" hidden>Vis flere</button>
  <div class="ops-hits" id="op-results"></div>
</section>

<div id="rails">
<section class="wrap rail">
  {
            self.sec_head(
                "02",
                "Håndplukket",
                f'<a class="link" href="{self.url()}?source=curated" data-source-link>Alle {len(self.curated)} håndplukkede →</a>',
            )
        }
  <p class="rail__intro">Skrevet for hånd: hva API-et gir deg, hvordan du får tilgang, og et kall som virker.</p>
  <div class="grid">{"".join(self.card_html(a) for a in featured)}</div>
</section>

<section class="wrap rail rail--split">
  <div>
    {self.sec_head("03", "Etter kategori", "håndplukkede oppføringer")}
    <ul class="keyval bars">{bars(categories)}</ul>
  </div>
  <div>
    {
            self.sec_head(
                "04",
                "Flest API-er",
                f'<a class="link" href="{self.url("leverandorer/")}">Alle leverandører →</a>',
            )
        }
    <ul class="keyval bars">{bars(top_providers)}</ul>
  </div>
</section>

<section class="band"><div class="wrap">
  {self.sec_head("05", "For terminalen og for agenter")}
  <div class="band__inner">
  <div class="band__copy">
    <p>Samme register, tre innganger: en CLI som søker lokalt, en MCP-server som gir en KI-assistent
      verktøyene <code>search_apis</code> og <code>search_operations</code>, og en tekstfil som kan limes rett inn i en prompt.</p>
    <p><a class="link" href="{
            REPO
        }#for-ai-assistants">Oppsett for Claude Code og andre MCP-klienter →</a></p>
  </div>
  {terminal}
  </div>
</div></section>

<section class="wrap rail">
  {self.sec_head("06", "Sist endret i Felles datakatalog", "etatenes egne oppdateringer")}
  <ol class="list">{
            "".join(self.row_html(a, note=f"endret {a['modified'][:10]}") for a in latest)
        }</ol>
</section>

<section class="wrap rail" aria-labelledby="om-h">
  {self.sec_head("07", "Om registeret", heading_id="om-h")}
  <div class="prose">
    <p>norapi samler norske API-er, eller apier som mange skriver, fra stat, kommune, fylke og statlige selskaper,
      pluss private tjenester som norske utviklere bruker mye. Grunnlaget er
      <a href="https://data.norge.no/data-services">Felles datakatalog</a>. På toppen kommer {
            len(self.curated)
        } håndplukkede oppføringer
      med tilgang, autentisering og et kall som virker, og endepunktene fra {
            self.spec_api_count
        } API-er med OpenAPI-spesifikasjon.
      {
            nb_int(open_count)
        } av dem er åpne, mange av dem åpne data du kan hente uten nøkkel eller avtale.</p>
    <p>Leter du etter noe bestemt, start her:</p>
  </div>
  <ul class="related om-guides">{
            "".join(
                f'<li><a href="{self.url("guide/" + g["slug"] + "/")}">{e(self.guide(g["slug"])["h1"])}</a>'
                f'<span class="n">{nb_int(len(self.guide(g["slug"])["apis"]))}</span></li>'
                for g in GUIDES
            )
        }</ul>
  <p class="prose" lang="en" style="margin-top:var(--space-md)">In English: <a class="link" href="{
            self.url("en/")
        }" hreflang="en">Norwegian APIs, a searchable directory →</a></p>
</section>
</div>
</main>
"""
        org_id = self.canonical + "#organization"
        jsonld = [
            {
                # The publisher, with the logo Google shows next to results from the site.
                "@context": "https://schema.org",
                "@type": "Organization",
                "@id": org_id,
                "name": "norapi",
                "url": self.canonical,
                "logo": {
                    "@type": "ImageObject",
                    "url": self.curl("assets/icon-512.png"),
                    "width": 512,
                    "height": 512,
                },
                "description": "Oversikt over norske API-er fra stat, kommune og privat sektor, for utviklere og KI-agenter.",
                "sameAs": [REPO],
            },
            {
                "@context": "https://schema.org",
                "@type": "WebSite",
                "name": "norapi",
                "alternateName": ["Norske API-er", "norapi.no"],
                "url": self.canonical,
                "publisher": {"@id": org_id},
                "description": "Søkbart register over norske offentlige API-er, for utviklere og KI-agenter.",
                "inLanguage": "nb",
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": {
                        "@type": "EntryPoint",
                        "urlTemplate": f"{self.canonical}?q={{search_term_string}}",
                    },
                    "query-input": "required name=search_term_string",
                },
            },
            {
                "@context": "https://schema.org",
                "@type": "Dataset",
                "name": "norapi registry",
                "description": "Metadata om norske offentlige API-er: tilgang, autentisering, formater, dokumentasjon og endepunkter.",
                "url": self.canonical,
                # Each JSON-LD block is its own script, so a bare {"@id": org_id} does not resolve
                # for Google's Dataset check, which then reports "creator" as missing.
                "creator": {
                    "@type": "Organization",
                    "@id": org_id,
                    "name": "norapi",
                    "url": self.canonical,
                },
                "dateModified": self.generated,
                "spatialCoverage": "Norge",
                "license": "https://opensource.org/licenses/MIT",
                "isAccessibleForFree": True,
                "keywords": [
                    "norske API-er",
                    "API-oversikt",
                    "offentlige API-er",
                    "åpne data",
                    "Maskinporten",
                    "OpenAPI",
                    "Norwegian APIs",
                ],
                "distribution": [
                    {
                        "@type": "DataDownload",
                        "encodingFormat": "application/json",
                        "contentUrl": self.curl("registry.json"),
                    },
                    {
                        "@type": "DataDownload",
                        "encodingFormat": "text/markdown",
                        "contentUrl": self.curl("llms.txt"),
                    },
                ],
            },
        ]
        return self.layout(
            title="norapi",
            description=f"Søkbar oversikt over {nb_int(len(self.apis))} norske API-er (apier) fra stat, kommune og privat sektor: åpne API-er uten nøkkel, Maskinporten-API-er, dokumentasjon og kall som virker. For utviklere og KI-agenter.",
            path="",
            body=body,
            jsonld=jsonld,
            current="index",
            alternates=LANDING_ALTERNATES,
        )

    def api_page_title(self, api: dict[str, Any]) -> str:
        """People search for "<name> api": say API in the title when the name itself does not."""
        provider = api["provider"]["name"]
        if _API_WORD.search(api["title"]):
            return f"{api['title']} ({provider})"
        return f"{api['title']}: API fra {provider}"

    @staticmethod
    def provider_page_title(name: str, count: int) -> str:
        """People search for "<provider> api": name it, before any parenthesis, unless it says API."""
        if _API_WORD.search(name):
            label = name
        elif " (" in name:
            head, rest = name.split(" (", 1)
            label = f"{head} API ({rest}"
        else:
            label = f"{name} API"
        if count == 1:
            return f"{label}: tilgang og dokumentasjon"
        return f"{label}: {count} API-er, tilgang og dokumentasjon"

    def api_page_description(self, api: dict[str, Any], limit: int = 300) -> str:
        """The summary, then the facts a searcher filters on: access, auth and formats."""
        summary = (api.get("summary") or f"{api['title']} fra {api['provider']['name']}").strip()
        facts = [ACCESS_DESC[api["access"]]] if api["access"] in ACCESS_DESC else []
        if api["auth"] in AUTH_DESC:
            facts.append(AUTH_DESC[api["auth"]])
        facts += (api.get("formats") or [])[:3]
        tail = f" {', '.join(facts)}." if facts else ""
        if len(summary) + len(tail) > limit:
            summary = summary[: limit - len(tail) - 1].rstrip() + "…"
        return summary + tail

    def auth_fact(self, api: dict[str, Any]) -> str:
        label = e(AUTH_LABEL[api["auth"]])
        slug = GUIDE_FOR_AUTH.get(api["auth"])
        if api["auth"] == "none" and api["access"] == "open":
            slug = "apier-uten-nokkel"
        return f'<a href="{self.url(f"guide/{slug}/")}">{label}</a>' if slug else label

    def page_api(self, api: dict[str, Any]) -> str:
        provider = api["provider"]
        pslug = api["_provider_slug"]
        crumbs, crumbs_ld = self.breadcrumbs(
            [("norapi", ""), (provider["name"], f"leverandor/{pslug}/"), (api["title"], None)]
        )
        source = api["source"]
        access_from = {
            "geonorge": "fra Geonorge",
            "fdk-dataset": "fra datasettene tjenesten leverer",
            "conflict": "Geonorge og datasettene er uenige; den strengeste verdien er brukt",
            "review": f"sjekket for hånd {source.get('access_checked', '')}: {source.get('access_note', '')}",
        }.get(source.get("access_from") or "")
        auth_from = (
            f"sjekket med et anonymt kall {source.get('auth_checked', '')}"
            if source.get("auth_from") == "probe"
            else None
        )
        facts: list[tuple[str, str]] = [
            (
                "Tilgang",
                e(ACCESS_LABEL[api["access"]])
                + (f'<br><span class="meta">{e(access_from)}</span>' if access_from else ""),
            ),
            (
                "Autentisering",
                self.auth_fact(api)
                + (f'<br><span class="meta">{e(auth_from)}</span>' if auth_from else ""),
            ),
        ]
        if api.get("formats"):
            facts.append(("Formater", e(", ".join(api["formats"]))))
        if api.get("category"):
            facts.append(
                (
                    "Kategori",
                    f'<a href="{self.url("kategori/" + api["category"] + "/")}">{e(CATEGORIES[api["category"]])}</a>',
                )
            )
        if api.get("license"):
            lic = api["license"]
            facts.append(
                (
                    "Lisens",
                    f'<a href="{e(lic)}">{e(_short_url(lic))}</a>'
                    if lic.startswith("http")
                    else e(lic),
                )
            )
        if api.get("docs_url"):
            facts.append(
                (
                    "Dokumentasjon",
                    f'<a href="{safe_href(api["docs_url"])}" title="{e(api["docs_url"])}">{e(_link_label(api["docs_url"]))} →</a>',
                )
            )
        if api.get("spec_url"):
            facts.append(
                (
                    "Spesifikasjon",
                    f'<a href="{safe_href(api["spec_url"])}" title="{e(api["spec_url"])}">{e(_link_label(api["spec_url"]))} →</a>',
                )
            )
        for endpoint in (api.get("endpoints") or [])[:3]:
            facts.append(("Endepunkt", f"<code>{e(endpoint)}</code>"))
        if len(api.get("endpoints") or []) > 3:
            facts.append(
                (
                    "",
                    f'<span class="meta">+ {len(api["endpoints"]) - 3} endepunkter til i registry.json</span>',
                )
            )
        if api.get("spec"):
            spec = api["spec"]
            facts.append(
                ("OpenAPI", e(f"{spec.get('format', '')}, {spec.get('operations', 0)} operasjoner"))
            )
        if api.get("status"):
            facts.append(("Status", e(_short_url(api["status"]))))
        if api.get("modified"):
            facts.append(("Sist endret", e(api["modified"][:10])))
        if api["source"].get("catalogue_url"):
            facts.append(
                (
                    "Kilde",
                    f'<a href="{safe_href(api["source"]["catalogue_url"])}">data.norge.no →</a>',
                )
            )
        facts.append(
            (
                "Oppføring",
                e(
                    "håndplukket"
                    if api["source"]["kind"] == "curated"
                    else "håndplukket, utfylt fra Felles datakatalog"
                    if api["source"]["kind"] == "curated+fdk"
                    else "høstet fra Felles datakatalog"
                ),
            )
        )
        facts_html = "".join(f"<div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in facts)

        check_note = ""
        if api.get("checks"):
            checks = api["checks"]
            bits = []
            for key, label in (
                ("docs_url", "dok"),
                ("spec_url", "spec"),
                ("endpoint", "endepunkt"),
            ):
                probe = checks.get(key)
                if isinstance(probe, dict):
                    verdict = {"ok": "ok", "answers": "svarer", "missing": "mangler"}.get(
                        probe.get("verdict"), ""
                    )
                    light = {"ok": "ok", "answers": "warn"}.get(probe.get("verdict"), "bad")
                    text = f"{label} {probe.get('status') or probe.get('error')} {verdict}".strip()
                    bits.append(
                        f'<li><span class="light light--{light}" aria-hidden="true"></span>'
                        f"{e(text)}</li>"
                    )
            if bits:
                check_note = (
                    f'<div class="checks"><p class="checks__title">Lenkesjekk {e(checks.get("checked_at", "")[:10])}</p>'
                    f'<ul class="checks__list">{"".join(bits)}</ul></div>'
                )

        issue_title = f"Rettelse: {api['title']} ({api['id']})"
        edit_link = ""
        if api["source"].get("file"):
            edit_link = f'<a class="link" href="{REPO}/blob/main/registry/curated/{e(api["source"]["file"])}">Rediger kilden på GitHub →</a>'
        actions = (
            f'<div class="facts__actions">'
            f'<a class="link" href="{ISSUES}?template=feil-i-oppforing.yml&title={e(issue_title)}">Meld en feil i oppføringen →</a>'
            f"{edit_link}</div>"
        )

        sections: list[str] = []
        if api.get("caveats"):
            sections.append(
                '<section class="caveats" aria-labelledby="caveats-h"><h2 id="caveats-h">Forbehold</h2><ul>'
                + "".join(f"<li>{e(c)}</li>" for c in api["caveats"])
                + "</ul></section>"
            )
        if api.get("behaviour"):
            sections.append(
                '<section class="prose" aria-labelledby="behaviour-h">'
                '<h2 id="behaviour-h">Oppførsel</h2>'
                f"<p>{e(api['behaviour'])}</p></section>"
            )
        if api.get("owner_terms"):
            sections.append(
                '<section class="prose" aria-labelledby="terms-h">'
                '<h2 id="terms-h">Eierens vilkår</h2>'
                f"<p>{e(api['owner_terms'])}</p></section>"
            )
        description = (api.get("description") or "").strip()
        long_description = len(description) > 420
        lede_text = (
            description if description and not long_description else (api.get("summary") or "")
        )
        if description and long_description:
            paragraphs = "".join(
                f"<p>{e(p.strip())}</p>" for p in api["description"].split("\n") if p.strip()
            )
            sections.append(f'<section class="prose"><h2>Om API-et</h2>{paragraphs}</section>')
        if api.get("quick_start"):
            sections.append(
                "<section><h2>Kom i gang</h2>"
                + self.code_figure(
                    "kjør dette", e(api["quick_start"].strip()), copy_id="quickstart"
                )
                + self.sample_figure(api["id"])
                + "</section>"
            )
        ops = self.ops_by_api.get(api["id"], [])
        if ops:
            sections.append(self.operations_section(ops))
        siblings = [a for a in self.providers[pslug]["apis"] if a["id"] != api["id"]][:8]
        if siblings:
            sections.append(
                f'<section><h2>Flere fra {e(provider["name"])} <span class="count">({len(self.providers[pslug]["apis"]) - 1})</span></h2>'
                '<ul class="related">'
                + "".join(
                    f'<li><a href="{self.url("api/" + s["id"] + "/")}">{e(s["title"])}</a><span class="n">{e(ACCESS_LABEL[s["access"]])}</span></li>'
                    for s in siblings
                )
                + f'</ul><p style="margin-top:var(--space-sm)"><a class="link" href="{self.url("leverandor/" + pslug + "/")}">Alle fra {e(provider["name"])} →</a></p></section>'
            )

        body = f"""
<main class="wrap page">
{crumbs}
<header class="api-head">
  <p class="eyebrow"><span class="eyebrow__n">API</span><span class="mono">{e(api["id"])}</span></p>
  <h1>{e(api["title"])}</h1>
  <p class="api-head__provider">Levert av <a href="{self.url("leverandor/" + pslug + "/")}">{e(provider["name"])}</a>{f' <span class="mono">· org.nr. {e(provider["orgnr"])}</span>' if provider.get("orgnr") else ""}</p>
  <div class="badges">{self.badges_html(api, 4)}</div>
  <p class="lede">{e(lede_text)}</p>
</header>
<div class="api-body">
  <aside class="api-facts"><h2 class="visually-hidden">Fakta</h2><div class="facts-box ticked"><dl class="facts">{facts_html}</dl>{check_note}</div>{actions}</aside>
  <div class="api-main">{"".join(sections)}</div>
</div>
</main>
"""
        webapi: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "WebAPI",
            "name": api["title"],
            "description": api.get("summary") or api["title"],
            "url": self.curl(f"api/{api['id']}/"),
            "provider": {"@type": "Organization", "name": provider["name"]},
            "isAccessibleForFree": api["access"] == "open",
            "inLanguage": "nb",
        }
        if provider.get("orgnr"):
            webapi["provider"]["identifier"] = provider["orgnr"]
        if api.get("docs_url"):
            webapi["documentation"] = api["docs_url"]
        if api.get("license") and api["license"].startswith("http"):
            webapi["license"] = api["license"]
        return self.layout(
            title=self.api_page_title(api),
            description=self.api_page_description(api),
            path=f"api/{api['id']}/",
            body=body,
            jsonld=[webapi, crumbs_ld],
            og_type="article",
        )

    def operations_section(self, ops: list[dict[str, Any]]) -> str:
        by_tag: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for op in ops:
            by_tag[(op.get("tags") or ["(uten tag)"])[0]].append(op)
        groups = []
        for tag, items in sorted(by_tag.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            rows = "".join(
                f'<li><span class="method method--{op["method"].lower()}">{e(op["method"])}</span>'
                f"<code>{e(op['path'])}</code>"
                + (
                    f'<span class="op__summary">{e(op.get("summary") or op.get("description") or "")}</span>'
                    if op.get("summary") or op.get("description")
                    else ""
                )
                + "</li>"
                for op in sorted(items, key=lambda o: (o["path"], o["method"]))
            )
            heading = f'<p class="ops-tag">{e(tag)} · {len(items)}</p>' if len(by_tag) > 1 else ""
            groups.append(f'{heading}<ul class="ops">{rows}</ul>')
        body = "".join(groups[:6])
        if len(groups) > 6:
            body += f'<details class="ops-more"><summary>Vis {len(groups) - 6} grupper til</summary>{"".join(groups[6:])}</details>'
        return (
            f'<section><h2>Endepunkter <span class="count">({len(ops)})</span></h2>{body}</section>'
        )

    def page_provider(self, provider: dict[str, Any]) -> str:
        apis = sorted(provider["apis"], key=lambda a: (a["source"]["kind"] == "fdk", a["title"]))
        crumbs, crumbs_ld = self.breadcrumbs(
            [("norapi", ""), ("Leverandører", "leverandorer/"), (provider["name"], None)]
        )
        meta = [f"{len(apis)} API-er"]
        if provider.get("sector"):
            meta.append(SECTOR_LABEL.get(provider["sector"], provider["sector"]))
        if provider.get("orgnr"):
            meta.append(f"org.nr. {provider['orgnr']}")
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><p class="eyebrow"><span class="eyebrow__n">Leverandør</span></p><h1>{e(provider["name"])}</h1><p class="meta">{e(" · ".join(meta))}</p></header>
<ol class="list">{"".join(self.row_html(a) for a in apis)}</ol>
</main>
"""
        ld: dict[str, Any] = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": provider["name"],
            "url": self.curl(f"leverandor/{provider['slug']}/"),
        }
        if provider.get("orgnr"):
            ld["identifier"] = provider["orgnr"]
        return self.layout(
            title=self.provider_page_title(provider["name"], len(apis)),
            description=f"API-er fra {provider['name']} i norapi-registeret: {', '.join(a['title'] for a in apis[:5])}.",
            path=f"leverandor/{provider['slug']}/",
            body=body,
            jsonld=[ld, crumbs_ld],
            current="providers",
        )

    def page_providers(self) -> str:
        providers = sorted(self.providers.values(), key=lambda p: (-len(p["apis"]), p["name"]))
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), ("Leverandører", None)])
        half = (len(providers) + 1) // 2

        def col(items: list[dict[str, Any]]) -> str:
            return (
                '<ul class="keyval">'
                + "".join(
                    f'<li><a href="{self.url("leverandor/" + p["slug"] + "/")}">{e(p["name"])}</a><span class="n">{len(p["apis"])}</span></li>'
                    for p in items
                )
                + "</ul>"
            )

        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><p class="eyebrow"><span class="eyebrow__n">Register</span><span>Alle organisasjoner med API-er</span></p><h1>Leverandører</h1><p class="meta">{len(providers)} organisasjoner · sortert etter antall API-er</p></header>
<div class="columns">{col(providers[:half])}{col(providers[half:])}</div>
</main>
"""
        return self.layout(
            title="Leverandører",
            description=f"{len(providers)} norske organisasjoner som tilbyr API-er, med antall API-er per leverandør.",
            path="leverandorer/",
            body=body,
            jsonld=[crumbs_ld],
            current="providers",
        )

    def page_category(self, key: str, label: str, apis: list[dict[str, Any]]) -> str:
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), (label, None)])
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><p class="eyebrow"><span class="eyebrow__n">Kategori</span></p><h1>{e(label)}</h1><p class="meta">{len(apis)} håndplukkede API-er i kategorien</p></header>
<ol class="list">{"".join(self.row_html(a) for a in sorted(apis, key=lambda a: a["title"]))}</ol>
</main>
"""
        return self.layout(
            title=label,
            description=f"Norske API-er innen {label.lower()}: {', '.join(a['title'] for a in apis[:5])}.",
            path=f"kategori/{key}/",
            body=body,
            jsonld=[crumbs_ld],
        )

    # ----- guides: landing pages for the questions people search with -----
    def guide(self, slug: str) -> dict[str, Any]:
        """Title, copy and the entries behind one guide page; computed once, reused by the front page."""
        if slug in self._guides:
            return self._guides[slug]
        by_title = lambda a: a["title"].lower()  # noqa: E731
        if slug == "apier-uten-nokkel":
            apis = [a for a in self.apis if a["access"] == "open" and a["auth"] == "none"]
            guide = {
                "title": "Gratis norske API-er uten nøkkel og innlogging",
                "h1": "Gratis norske API-er uten nøkkel",
                "eyebrow": "Åpne API-er",
                "description": f"{nb_int(len(apis))} norske API-er som svarer uten API-nøkkel, avtale eller innlogging: kart, vær, transport, statistikk og registre, mange med et kall du kan kjøre med curl.",
                "intro": (
                    "<p>Disse API-ene svarer på et vanlig kall uten nøkkel, avtale eller innlogging, så du kan prøve dem "
                    "rett fra terminalen. De håndplukkede har et kall som virker under «Kom i gang» på API-siden.</p>"
                    "<p>Gratis å kalle betyr ikke fritt fram: hvert API har egne vilkår og bruksgrenser, og noen ber om "
                    "en User-Agent som sier hvem du er. Tilgangen kommer fra leverandøren i Felles datakatalog, fra en "
                    "sjekk for hånd eller fra et anonymt kall, og API-siden sier hvilket.</p>"
                ),
            }
            curated = [a for a in apis if a["source"]["kind"] != "fdk"]
            groups = self._by_category(curated)
            rest = sorted((a for a in apis if a["source"]["kind"] == "fdk"), key=by_title)
            if rest:
                half = (len(rest) + 1) // 2
                groups.append(
                    (
                        "fdk",
                        "Flere åpne API-er fra Felles datakatalog",
                        len(rest),
                        '<div class="columns">'
                        + self._link_list(rest[:half])
                        + self._link_list(rest[half:])
                        + "</div>",
                    )
                )
        elif slug == "maskinporten":
            apis = [a for a in self.apis if a["auth"] == "maskinporten"]
            top = [name.split(" (")[0] for name, _ in self._provider_counts(apis)[:3]]
            guide = {
                "title": "Maskinporten-API-er: liste og slik får du tilgang",
                "h1": "API-er som bruker Maskinporten",
                "eyebrow": "Autentisering",
                "description": f"{nb_int(len(apis))} norske API-er som krever Maskinporten, fra {', '.join(top)} og flere, og hvordan virksomheten din får tilgang.",
                "intro": (
                    "<p>Maskinporten er Digitaliseringsdirektoratets tjeneste for maskin-til-maskin-tilgang mellom "
                    "virksomheter. I stedet for en API-nøkkel henter systemet ditt et kortlivet tilgangstoken med de "
                    "scopene API-eieren har gitt virksomheten din tilgang til.</p>"
                    "<h2>Slik får du tilgang</h2><ol>"
                    "<li>Virksomheten trenger et norsk organisasjonsnummer. Maskinporten er for virksomheter, ikke privatpersoner.</li>"
                    "<li>Be API-eieren om tilgang til scopet. Mange API-er krever en avtale eller et formål først; "
                    "API-siden og eierens dokumentasjon sier hva som gjelder.</li>"
                    "<li>Opprett en Maskinporten-klient i Samarbeidsportalen, Digdirs selvbetjening, først i testmiljøet, "
                    "og knytt den til virksomhetssertifikatet eller en egen nøkkel.</li>"
                    "<li>Signer en JWT-grant med nøkkelen og veksle den mot et tilgangstoken hos Maskinporten. Send tokenet "
                    "som <code>Authorization: Bearer</code> til API-et. Noen API-er, som Altinn, veksler det videre i et eget token.</li>"
                    '</ol><p>Les mer i <a href="https://docs.digdir.no/docs/Maskinporten/">Digdirs dokumentasjon for Maskinporten</a>.</p>'
                ),
            }
            groups = self._by_provider(apis)
        elif slug == "api-nokkel":
            apis = [a for a in self.apis if a["auth"] == "api-key"]
            guide = {
                "title": "Norske API-er med API-nøkkel",
                "h1": "Norske API-er med API-nøkkel",
                "eyebrow": "Autentisering",
                "description": f"{nb_int(len(apis))} norske API-er som krever en API-nøkkel, med lenke til dokumentasjonen som forklarer hvor du registrerer deg.",
                "intro": (
                    "<p>Disse API-ene krever en nøkkel i en header eller i adressen. Du registrerer deg hos leverandøren, "
                    "ofte i en egen utviklerportal; lenken under «Dokumentasjon» på API-siden går dit. Nøkkelen er knyttet "
                    "til deg eller virksomheten din, så hold den utenfor kode du deler.</p>"
                ),
            }
            groups = self._by_provider(apis)
        elif slug == "openapi":
            apis = sorted(
                (a for a in self.apis if self.ops_by_api.get(a["id"])),
                key=lambda a: (-len(self.ops_by_api[a["id"]]), by_title(a)),
            )
            guide = {
                "title": "Norske API-er med OpenAPI- og Swagger-spesifikasjon",
                "h1": "Norske API-er med OpenAPI-spesifikasjon",
                "eyebrow": "Spesifikasjoner",
                "description": f"{nb_int(len(apis))} norske API-er med en OpenAPI- eller Swagger-spesifikasjon, med {nb_int(self.op_count)} endepunkter indeksert og søkbare.",
                "intro": (
                    f"<p>For disse API-ene har norapi hentet OpenAPI- eller Swagger-dokumentet og indeksert endepunktene, "
                    f"{nb_int(self.op_count)} i alt. Hver API-side lister endepunktene med metode, sti og beskrivelse, og "
                    "spesifikasjonen kan brukes til å generere en klient.</p>"
                    '<p>Søk på tvers av alle endepunktene med <code>uv run norapi ops "…"</code>, eller med verktøyet '
                    "<code>search_operations</code> i MCP-serveren.</p>"
                ),
            }
            groups = [("alle", "Sortert etter antall endepunkter", len(apis), self._rows(apis))]
        else:
            raise KeyError(slug)
        guide["answers"] = self._guide_answers(slug, apis)
        guide.update(slug=slug, apis=apis, groups=groups)
        self._guides[slug] = guide
        return guide

    def _guide_answers(self, slug: str, apis: list[dict[str, Any]]) -> list[tuple[str, str]]:
        """The question a guide answers, answered in a sentence or two from the registry's own numbers.

        Shown first on the page and given as FAQPage data, so a searcher or an answer engine gets
        the answer without reading the list.
        """
        n = nb_int(len(apis))
        names = [name for name, _ in self._provider_counts(apis)[:3]]
        top = ", ".join(names[:-1]) + " og " + names[-1] if len(names) > 1 else "".join(names)
        if slug == "apier-uten-nokkel":
            return [
                (
                    "Hvilke norske API-er er gratis?",
                    f"norapi har {n} norske API-er som svarer uten API-nøkkel, avtale eller innlogging. "
                    f"Flest kommer fra {top}. De er gratis å kalle, men hvert API har egne vilkår og bruksgrenser.",
                ),
                (
                    "Trenger jeg en API-nøkkel for å bruke dem?",
                    "Nei. Disse API-ene svarer på et vanlig kall, så du kan prøve dem rett fra terminalen "
                    "med curl. Noen ber om en User-Agent som sier hvem du er.",
                ),
            ]
        if slug == "maskinporten":
            return [
                (
                    "Hva er Maskinporten?",
                    "Maskinporten er Digitaliseringsdirektoratets tjeneste for maskin-til-maskin-tilgang "
                    "mellom virksomheter. Systemet ditt henter et kortlivet tilgangstoken i stedet for å "
                    f"bruke en API-nøkkel. {n} API-er i norapi bruker Maskinporten, flest fra {top}.",
                ),
                (
                    "Kan privatpersoner bruke Maskinporten?",
                    "Nei. Maskinporten er for virksomheter med norsk organisasjonsnummer, og API-eieren må "
                    "gi virksomheten tilgang til scopet.",
                ),
            ]
        if slug == "api-nokkel":
            return [
                (
                    "Hvordan får jeg en API-nøkkel til et norsk API?",
                    "Du registrerer deg hos leverandøren, ofte i en egen utviklerportal. Lenken under "
                    "«Dokumentasjon» på hver API-side i norapi går dit.",
                ),
                (
                    "Hvor mange norske API-er krever API-nøkkel?",
                    f"norapi har {n} norske API-er som krever en API-nøkkel, flest fra {top}.",
                ),
            ]
        if slug == "openapi":
            titles = [a["title"] for a in apis[:3]]
            most = (
                ", ".join(titles[:-1]) + " og " + titles[-1] if len(titles) > 1 else "".join(titles)
            )
            return [
                (
                    "Hvilke norske API-er har OpenAPI-spesifikasjon?",
                    f"norapi har hentet OpenAPI- eller Swagger-dokumentet for {n} norske API-er og indeksert "
                    f"{nb_int(self.op_count)} endepunkter. Flest endepunkter har {most}.",
                ),
            ]
        return []

    def _rows(self, apis: list[dict[str, Any]]) -> str:
        return f'<ol class="list">{"".join(self.row_html(a) for a in apis)}</ol>'

    def _link_list(self, apis: list[dict[str, Any]]) -> str:
        return (
            '<ul class="keyval">'
            + "".join(
                f'<li><a href="{self.url("api/" + a["id"] + "/")}">{e(a["title"])}</a>'
                f'<span class="n">{e(a["provider"]["name"][:28])}</span></li>'
                for a in apis
            )
            + "</ul>"
        )

    @staticmethod
    def _provider_counts(apis: list[dict[str, Any]]) -> list[tuple[str, int]]:
        counts: dict[str, int] = defaultdict(int)
        for a in apis:
            counts[a["provider"]["name"]] += 1
        return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))

    def _by_provider(self, apis: list[dict[str, Any]]) -> list[tuple[str, str, int, str]]:
        groups = []
        for name, n in self._provider_counts(apis):
            members = sorted(
                (a for a in apis if a["provider"]["name"] == name), key=lambda a: a["title"].lower()
            )
            groups.append((slugify(name, 50), name, n, self._rows(members)))
        return groups

    def _by_category(self, apis: list[dict[str, Any]]) -> list[tuple[str, str, int, str]]:
        groups = []
        for key, label in CATEGORIES.items():
            members = [a for a in apis if (a.get("category") or "annet") == key]
            if members:
                members.sort(key=lambda a: (not a.get("quick_start"), a["title"].lower()))
                groups.append((key, label, len(members), self._rows(members)))
        return groups

    def page_guide(self, slug: str) -> str:
        g = self.guide(slug)
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), (g["h1"], None)])
        toc = (
            '<nav class="guide-toc" aria-label="Innhold"><ul>'
            + "".join(
                f'<li><a href="#{e(key)}">{e(label)}</a> <span class="count">{n}</span></li>'
                for key, label, n, _ in g["groups"]
            )
            + "</ul></nav>"
            if len(g["groups"]) > 1
            else ""
        )
        groups = "".join(
            f'<section class="guide-group" id="{e(key)}" aria-labelledby="{e(key)}-h">'
            f'<h2 id="{e(key)}-h">{e(label)} <span class="count">({n})</span></h2>{html_}</section>'
            for key, label, n, html_ in g["groups"]
        )
        others = "".join(
            f'<li><a href="{self.url("guide/" + o["slug"] + "/")}">{e(self.guide(o["slug"])["h1"])}</a>'
            f'<span class="n">{nb_int(len(self.guide(o["slug"])["apis"]))}</span></li>'
            for o in GUIDES
            if o["slug"] != slug
        )
        answers = (
            '<section class="text guide-answers" aria-labelledby="answers-h">'
            '<h2 id="answers-h">Kort svar</h2>'
            + "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in g["answers"])
            + "</section>"
            if g["answers"]
            else ""
        )
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><p class="eyebrow"><span class="eyebrow__n">Guide</span><span>{e(g["eyebrow"])}</span></p><h1>{e(g["h1"])}</h1><p class="meta">{nb_int(len(g["apis"]))} API-er · oppdatert {e(self.generated)}</p></header>
{answers}<div class="text guide-intro">{g["intro"]}</div>
{toc}
{groups}
<section class="guide-group" aria-labelledby="more-h"><h2 id="more-h">Andre guider</h2><ul class="related">{others}</ul></section>
</main>
"""
        item_list = {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": g["h1"],
            "numberOfItems": len(g["apis"]),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "url": self.curl(f"api/{a['id']}/"),
                    "name": a["title"],
                }
                for i, a in enumerate(g["apis"][:100], start=1)
            ],
        }
        return self.layout(
            title=g["title"],
            description=g["description"],
            path=f"guide/{slug}/",
            body=body,
            jsonld=[item_list, crumbs_ld, *self._faq_ld(g["answers"])],
        )

    @staticmethod
    def _faq_ld(answers: list[tuple[str, str]]) -> list[dict[str, Any]]:
        if not answers:
            return []
        return [
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": a},
                    }
                    for q, a in answers
                ],
            }
        ]

    def page_en(self) -> str:
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), ("In English", None)])
        open_none = len(self.guide("apier-uten-nokkel")["apis"])
        maskinporten = len(self.guide("maskinporten")["apis"])
        category_counts: dict[str, int] = defaultdict(int)
        for api in self.apis:
            if api.get("category"):
                category_counts[api["category"]] += 1
        categories = "".join(
            f'<li><a href="{self.url("kategori/" + key + "/")}">{e(CATEGORY_EN[key])}</a>'
            f'<span class="n">{category_counts[key]}</span></li>'
            for key in CATEGORIES
            if category_counts.get(key)
        )
        # the calls the front page console has seen answer, then one open API each from the biggest providers
        starters = [self.by_id[x["id"]] for x in self.samples]
        seen = {a["provider"]["name"] for a in starters}
        size = {p["name"]: len(p["apis"]) for p in self.providers.values()}
        for a in sorted(
            (
                a
                for a in self.curated
                if a.get("quick_start") and a["access"] == "open" and a["auth"] == "none"
            ),
            key=lambda a: (-size[a["provider"]["name"]], a["title"].lower()),
        ):
            if len(starters) >= 12:
                break
            if a["provider"]["name"] not in seen:
                starters.append(a)
                seen.add(a["provider"]["name"])

        def name_en(a: dict[str, Any]) -> str:
            en = (a.get("title_en") or "").strip()
            return en if en and not en.endswith(".") else a["title"]

        starter_rows = "".join(
            f'<li><a href="{self.url("api/" + a["id"] + "/")}">{e(name_en(a))}</a>'
            f'<span class="n">{e(a["provider"]["name"][:28])}</span></li>'
            for a in starters
        )
        glossary = [
            ("Åpen", "open, answers without an agreement"),
            ("Begrenset", "restricted, needs a key, an agreement or a login"),
            ("Ingen autentisering", "no authentication"),
            ("API-nøkkel", "API key"),
            ("Leverandør", "provider, the organisation behind the API"),
            ("Kom i gang", "getting started, a call you can run"),
            ("Forbehold", "caveats worth knowing before you build on it"),
            ("Kommune / fylke / stat", "municipality / county / central government"),
        ]
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><p class="eyebrow"><span class="eyebrow__n">English</span><span>Norwegian public APIs</span></p>
<h1>Norwegian APIs, in one searchable place.</h1>
<p class="lede">norapi lists {nb_int(len(self.apis))} APIs from Norwegian government agencies, municipalities and the companies
Norwegian developers use most: what each one gives you, whether it needs a key, Maskinporten or nothing at all,
and for {len(self.curated)} of them a call you can run. The site is in Norwegian, but API names, endpoints and examples read the same in any language.</p></header>
<div class="text en-part">
<h2>Where to start</h2>
<ul>
<li><a href="{self.url("guide/apier-uten-nokkel/")}">Open APIs with no key</a> ({nb_int(open_none)}): they answer a plain request, no sign-up.</li>
<li><a href="{self.url("guide/maskinporten/")}">APIs that use Maskinporten</a> ({nb_int(maskinporten)}): Maskinporten is the Norwegian government's
machine-to-machine OAuth2 service. Your organisation needs a Norwegian organisation number and access to the API owner's scope.</li>
<li><a href="{self.url("guide/openapi/")}">APIs with an OpenAPI specification</a> ({nb_int(self.spec_api_count)}), with {nb_int(self.op_count)} endpoints indexed.</li>
<li><a href="{self.url("leverandorer/")}">All {nb_int(len(self.providers))} providers</a>, or <a href="{self.url()}">search the registry</a> (English words work too).</li>
</ul>
<h2>Good first calls</h2>
</div>
<ul class="keyval en-list">{starter_rows}</ul>
<div class="text en-part">
<h2>By category</h2>
</div>
<ul class="keyval en-list">{categories}</ul>
<div class="text">
<h2>For developers and AI agents</h2>
<p>The same registry works from the terminal with a CLI, from an AI assistant through an MCP server with
<code>search_apis</code> and <code>search_operations</code>, and as <a href="{self.url("llms.txt")}">llms.txt</a>
and <a href="{self.url("registry.json")}">registry.json</a>. Setup is in the <a href="{REPO}">README on GitHub</a>.</p>
<h2>Norwegian words you will meet</h2>
<dl class="facts">{"".join(f"<dt>{e(nb)}</dt><dd>{e(en)}</dd>" for nb, en in glossary)}</dl>
<p>The metadata comes from <a href="https://data.norge.no/data-services">Felles datakatalog</a>, Norway's national data catalogue,
plus hand-written entries. Every API has its own terms.</p>
</div>
</main>
"""
        return self.layout(
            title="Norwegian APIs: a searchable directory of public APIs in Norway",
            description=f"A searchable directory of {nb_int(len(self.apis))} Norwegian APIs from government agencies, municipalities and companies: access, authentication, documentation and calls that work. Also as an MCP server and llms.txt.",
            path="en/",
            body=body,
            jsonld=[crumbs_ld],
            lang="en",
            alternates=LANDING_ALTERNATES,
        )

    def page_bidra(self) -> str:
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), ("Bidra", None)])
        example = e(
            "updated: 2026-10-15\n"
            'provider:\n  name: Eksempeletaten\n  orgnr: "123456789"\n  sector: stat\n'
            "apis:\n  - id: eksempeletaten-saker\n    title: Saksoppslag API\n"
            "    description: >-\n      Oppslag i saker per saksnummer, med status og dokumentliste.\n"
            "    category: offentlig-forvaltning\n    access: open\n    auth: none\n    formats: [JSON]\n"
            "    endpoints:\n      - https://api.eksempeletaten.no/saker/v1\n"
            "    docs_url: https://eksempeletaten.no/api\n    license: NLOD 2.0\n"
            "    keywords: [saker, saksnummer, innsyn]\n"
            '    quick_start: |\n      curl "https://api.eksempeletaten.no/saker/v1/2026-001"\n'
        )
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><h1>Bidra til registeret</h1>
<p class="lede">Felles datakatalog dekker mye, men ikke alt, og etatenes egne beskrivelser er ofte tynne.
Det som gjør registeret nyttig er håndplukkede oppføringer: hva API-et faktisk gir deg, hvordan du får tilgang,
og ett kall som virker. Kjenner du et API som mangler, eller ser en feil, er det tre måter å bidra på.</p></header>
<div class="text">
<h2>1. Foreslå et API i et skjema</h2>
<p>Det raskeste. Fyll ut <a href="{ISSUES}?template=nytt-api.yml">skjemaet for nytt API</a> på GitHub med navn, leverandør,
dokumentasjonslenke og hva det krever av tilgang. Vi legger det inn og krediterer deg i commit-meldingen.</p>
<h2>2. Meld en feil</h2>
<p>Hver API-side har lenken «Meld en feil i oppføringen». Den åpner et <a href="{ISSUES}?template=feil-i-oppforing.yml">utfylt skjema</a>
med API-ets id, så du bare trenger å skrive hva som er galt: død lenke, feil tilgangsnivå, utdatert beskrivelse.</p>
<h2>3. Send en pull request</h2>
<p>Håndplukkede oppføringer er én YAML-fil per leverandør i <code>registry/curated/</code>. Legg til et API slik,
kjør <code>uv run norapi build</code> og <code>uv run norapi check --curated-only</code>, og åpne en pull request.</p>
<pre tabindex="0">{example}</pre>
<p>Feltene <code>access</code> (open, restricted, non-public, unknown) og <code>auth</code> (none, api-key, maskinporten,
id-porten, oauth2, unknown) er faste verdier. <code>quick_start</code> skal være et kall som svarer uten avtale,
eller tydelig si hva som trengs. Finnes API-et allerede i Felles datakatalog, matcher vi på endepunkt eller
<code>merge_with</code>, og dine felter vinner over katalogens. Har API-et forbehold, som udokumentert grensesnitt,
begrensende vilkår eller innlogging for deler av det, skriv dem som korte punkter i <code>caveats</code>; de vises som
«Forbehold» på API-siden, i llms.txt og i MCP-svarene.</p>
<h2>Hva som hører hjemme her</h2>
<ul>
<li>API-er fra stat, kommune, fylke og statlige selskaper. Private tjenester tas med når de er åpne og brukes mye av norske utviklere.</li>
<li>Metadata og lenker, aldri dataene selv. Hvert API har egne vilkår, og registeret gjengir bare det leverandøren eller bidragsyteren skrev.</li>
<li>Ingen scraping av nettsider. Kildene er Felles datakatalog og håndskrevne oppføringer, se <a href="{REPO}/blob/main/docs/adr/0001-catalogues-and-curation-not-scraping.md">ADR-0001</a>.</li>
</ul>
<h2>Se også</h2>
<ul>
<li><a href="https://data.norge.no/data-services">data.norge.no</a>, den nasjonale katalogen registeret høster fra. Registrer API-et ditt der også, det er kilden alle andre bruker.</li>
<li><a href="https://github.com/iamkm1/Norway-Open-Data">Norway-Open-Data</a>, en TypeScript-SDK som pakker inn flere av de samme API-ene.</li>
<li><a href="https://datalandsbyen.norge.no/">Datalandsbyen</a>, Digdirs forum for folk som jobber med offentlige data.</li>
</ul>
</div>
</main>
"""
        return self.layout(
            title="Bidra",
            description="Foreslå et norsk API som mangler, meld en feil, eller send en pull request med en håndplukket oppføring.",
            path="bidra/",
            body=body,
            jsonld=[crumbs_ld],
            current="bidra",
        )

    def page_personvern(self) -> str:
        crumbs, crumbs_ld = self.breadcrumbs([("norapi", ""), ("Personvern", None)])
        body = f"""
<main class="wrap page">
{crumbs}
<header class="head-hang"><h1>Personvern</h1><p class="meta">sist oppdatert {e(self.generated)}</p></header>
<div class="text">
<p>norapi er en nettside uten innlogging, skjemaer som sender data, informasjonskapsler eller sporing.
Søket kjører i nettleseren din mot en nedlastet indeksfil, så søkeordene dine forlater ikke maskinen.</p>
<h2>Det som likevel registreres</h2>
<ul>
<li>Siden driftes hos Railway, på servere i EU (Nederland). Serveren og Railway logger IP-adresse og forespørsler for drift og feilsøking, etter
<a href="https://railway.com/legal/privacy">Railways personvernerklæring</a>. Loggene brukes ikke til statistikk eller profilering.</li>
<li>KI-verktøy som bruker MCP-serveren på <code>/mcp</code> sender søkeordene sine dit. Serveren logger at forespørselen kom (tid og IP-adresse), ikke hva den inneholdt.</li>
<li>Skrifttypene (Geist og Geist Mono, SIL Open Font License) ligger på samme server som siden. Ingen tredjepart får vite at du besøker den.</li>
<li>Temavalget (lyst eller mørkt) lagres i nettleseren din hvis du bytter det, og sendes ingen steder.</li>
<li>Lenker til dokumentasjon og endepunkter går til leverandørenes egne nettsteder, med deres vilkår.</li>
</ul>
<h2>Innhold om personer</h2>
<p>Registeret inneholder metadata om API-er, ikke personopplysninger. Kontaktpersoner fra Felles datakatalog tas ikke med.
Bidrag via GitHub følger GitHubs regler, og navnet ditt vises der du selv har valgt å vise det.</p>
<p>Spørsmål? <a href="{REPO}/issues">Åpne en sak på GitHub</a>.</p>
</div>
</main>
"""
        return self.layout(
            title="Personvern",
            description="Hvordan norapi behandler data: ingen sporing, ingen informasjonskapsler, søk som kjører i nettleseren.",
            path="personvern/",
            body=body,
            jsonld=[crumbs_ld],
        )

    def page_404(self) -> str:
        body = f"""
<main class="wrap page">
<header class="head-hang"><h1>Fant ikke siden</h1>
<p class="lede">Adressen finnes ikke i registeret. API-sider ligger under <code>/api/&lt;id&gt;/</code>, og id-er kan ha endret seg siden en lenke ble delt.</p></header>
<p><a class="btn btn--primary" href="{self.url()}">Til søket</a>  <a class="link" href="{self.url("leverandorer/")}" style="margin-left:var(--space-md)">Se alle leverandører →</a></p>
</main>
"""
        return self.layout(
            title="Fant ikke siden", description="Siden finnes ikke.", path="404.html", body=body
        )

    # ----- machine-readable -----
    def search_index(self) -> list[dict[str, Any]]:
        rows = []
        for api in self.apis:
            row: dict[str, Any] = {
                "id": api["id"],
                "t": api["title"],
                "s": api.get("summary"),
                "p": api["provider"]["name"],
                "ps": api["_provider_slug"],
                "a": api["access"],
                "u": api["auth"],
                "f": (api.get("formats") or [])[:4],
                "src": api["source"]["kind"],
            }
            if api.get("title_en"):
                row["e"] = api["title_en"]
            keywords = list(api.get("keywords") or []) + list(api.get("tags") or [])
            if keywords:
                row["k"] = keywords[:20]
            if api.get("category"):
                row["c"] = api["category"]
            if api.get("endpoints"):
                row["n"] = api["endpoints"][0]
            if api.get("quick_start"):
                row["q"] = 1
            if api.get("caveats"):
                row["w"] = 1
            ops = len(self.ops_by_api.get(api["id"], []))
            if ops:
                row["o"] = ops
            rows.append(row)
        return rows

    def ops_index(self) -> list[dict[str, Any]]:
        return [
            {
                "a": op["api_id"],
                "m": op["method"],
                "p": op["path"],
                "s": op.get("summary"),
                "n": self.by_id[op["api_id"]]["title"],
            }
            for api_id, ops in self.ops_by_api.items()
            if api_id in self.by_id
            for op in ops
        ]

    def manifest(self) -> str:
        """Web app manifest: name, colours and icons for home screens and browser UI."""
        icons = [
            {"src": self.url("assets/icon-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": self.url("assets/icon-512.png"), "sizes": "512x512", "type": "image/png"},
            {
                "src": self.url("assets/icon-maskable-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ]
        manifest = {
            "name": "norapi: norske API-er",
            "short_name": "norapi",
            "description": "Søkbar oversikt over norske offentlige og åpne API-er.",
            "lang": "nb",
            "start_url": self.url(),
            "scope": self.url(),
            "display": "standalone",
            "background_color": "#f7f5f0",
            "theme_color": "#1a1715",
            "icons": icons,
        }
        return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"

    def sitemap(self, paths: list[tuple[str, str | None]]) -> str:
        entries = "".join(
            f"<url><loc>{e(self.curl(p))}</loc>"
            + (f"<lastmod>{e(m)}</lastmod>" if m else "")
            + "</url>"
            for p, m in paths
        )
        return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>\n'


def _answers(checks: dict[str, Any]) -> bool:
    """Did the entry's endpoint (or, without one, its documentation) answer at the last check?"""
    probe = checks.get("endpoint") or checks.get("docs_url") or {}
    return isinstance(probe, dict) and probe.get("verdict") in ("ok", "answers")


def _bytes(n: int) -> str:
    if n < 1000:
        return f"{n} B"
    return f"{n / 1000:.1f} kB".replace(".", ",")


_JSON_TOKEN = re.compile(
    r'(?P<str>"(?:[^"\\]|\\.)*")(?P<colon>\s*:)?'
    r"|(?P<num>-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
    r"|(?P<lit>\b(?:true|false|null)\b)"
    r"|(?P<trim>…(?: \d+ (?:felt )?til)?)"
    r"|(?P<punct>[{}\[\],])"
)


def _highlight(line: str) -> str:
    """Escape one line of the trimmed JSON and wrap its tokens for colour. Plain text passes through."""
    out: list[str] = []
    pos = 0
    for m in _JSON_TOKEN.finditer(line):
        out.append(e(line[pos : m.start()]))
        if m.group("str") is not None:
            if m.group("colon") is not None:
                out.append(f'<span class="k">{e(m.group("str"))}</span>{e(m.group("colon"))}')
            else:
                out.append(f'<span class="s">{e(m.group("str"))}</span>')
        elif m.group("num") is not None:
            out.append(f'<span class="n">{e(m.group("num"))}</span>')
        elif m.group("lit") is not None:
            out.append(f'<span class="l">{e(m.group("lit"))}</span>')
        elif m.group("trim") is not None:
            out.append(f'<span class="t">{e(m.group("trim"))}</span>')
        else:
            out.append(f'<span class="p">{e(m.group("punct"))}</span>')
        pos = m.end()
    out.append(e(line[pos:]))
    return "".join(out)


def _link_label(url: str) -> str:
    """A label that reads: the host, plus the path only while the whole thing stays short."""
    from urllib.parse import urlparse

    parsed = urlparse(url)
    host = parsed.netloc or url
    path = parsed.path.rstrip("/")
    return host + path if path and len(host + path) <= 40 else host


def _jsonld(data: dict[str, Any]) -> str:
    """JSON for a <script> block: angle brackets and ampersands escaped so data cannot close the tag."""
    text = json.dumps(data, ensure_ascii=False)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def safe_href(url: str | None) -> str:
    """Only http(s) links are rendered as links; anything else becomes a dead anchor."""
    if url and url.startswith(("https://", "http://")):
        return e(url)
    return "#"


def _short_url(url: str) -> str:
    text = url.replace("https://", "").replace("http://", "").rstrip("/")
    return text if len(text) <= 48 else text[:45] + "…"


def generate_site(
    registry_dir: Path, out_dir: Path, base_url: str, canonical_url: str | None = None
) -> int:
    """Write the site for base_url. canonical_url, when it differs, makes this a mirror: links
    stay on base_url, but every page names its twin under canonical_url as the one to index."""
    registry = json.loads((registry_dir / "registry.json").read_text(encoding="utf-8"))
    operations_file = registry_dir / "operations.json"
    operations = (
        json.loads(operations_file.read_text(encoding="utf-8")).get("operations", [])
        if operations_file.exists()
        else []
    )
    samples_file = registry_dir / "samples.json"
    samples = (
        json.loads(samples_file.read_text(encoding="utf-8")).get("samples", [])
        if samples_file.exists()
        else []
    )
    site = Site(registry, operations, base_url, samples, canonical_url=canonical_url)

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    written = 0

    def put(path: str, content: str) -> None:
        nonlocal written
        target = out_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        written += 1

    paths: list[tuple[str, str | None]] = [("", site.generated)]
    put("index.html", site.page_index())
    for api in site.apis:
        put(f"api/{api['id']}/index.html", site.page_api(api))
        paths.append((f"api/{api['id']}/", (api.get("modified") or site.generated)[:10]))
    for provider in site.providers.values():
        put(f"leverandor/{provider['slug']}/index.html", site.page_provider(provider))
        paths.append((f"leverandor/{provider['slug']}/", site.generated))
    put("leverandorer/index.html", site.page_providers())
    paths.append(("leverandorer/", site.generated))
    by_category: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for api in site.apis:
        if api.get("category"):
            by_category[api["category"]].append(api)
    for key, apis in by_category.items():
        put(f"kategori/{key}/index.html", site.page_category(key, CATEGORIES[key], apis))
        paths.append((f"kategori/{key}/", site.generated))
    for guide in GUIDES:
        put(f"guide/{guide['slug']}/index.html", site.page_guide(guide["slug"]))
        paths.append((f"guide/{guide['slug']}/", site.generated))
    put("en/index.html", site.page_en())
    paths.append(("en/", site.generated))
    put("bidra/index.html", site.page_bidra())
    paths.append(("bidra/", site.generated))
    put("personvern/index.html", site.page_personvern())
    paths.append(("personvern/", site.generated))
    put("404.html", site.page_404())
    put("sitemap.xml", site.sitemap(paths))
    put("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site.curl('sitemap.xml')}\n")
    put(
        "search-index.json",
        json.dumps(site.search_index(), ensure_ascii=False, separators=(",", ":")),
    )
    put("ops-index.json", json.dumps(site.ops_index(), ensure_ascii=False, separators=(",", ":")))
    put("stats.json", json.dumps(registry_stats(registry, len(operations)), indent=1))
    put(".nojekyll", "")
    put("manifest.webmanifest", site.manifest())

    for name in ("registry.json", "llms.txt", "operations.json", "specs.json", "samples.json"):
        source = registry_dir / name
        if source.exists():
            shutil.copy(source, out_dir / name)
            written += 1
    assets_out = out_dir / "assets"
    shutil.copytree(ASSETS, assets_out)
    shutil.copy(ASSETS / "favicon.ico", out_dir / "favicon.ico")  # browsers ask for /favicon.ico
    written += sum(1 for f in assets_out.rglob("*") if f.is_file())
    (out_dir / "generated.json").write_text(
        json.dumps(
            {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "pages": len(paths)}
        ),
        encoding="utf-8",
    )
    return written
