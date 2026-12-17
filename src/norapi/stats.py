"""The registry's headline numbers, computed once for every place that shows them.

`stats.json` on the site carries them for other pages (r33hab.com reads it), and
`norapi readme-stats` writes them into the README's "What is inside" table, so neither
drifts from the registry when it is refreshed.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

README_START = "<!-- stats:start -->"
README_END = "<!-- stats:end -->"


def registry_stats(registry: dict[str, Any], operation_count: int) -> dict[str, Any]:
    """Counts from registry.json and the number of indexed OpenAPI operations."""
    apis = registry["apis"]

    def kind(api: dict[str, Any]) -> str:
        return api["source"]["kind"]

    harvested = [a for a in apis if "fdk" in kind(a)]
    return {
        "generated_at": registry["generated_at"],
        "apis": len(apis),
        "curated": sum(1 for a in apis if kind(a).startswith("curated")),
        "catalogue": sum(1 for a in harvested if kind(a) != "fdk-delisted"),
        "catalogue_also_curated": sum(1 for a in apis if kind(a) == "curated+fdk"),
        "catalogue_delisted": sum(1 for a in apis if kind(a) == "fdk-delisted"),
        "providers": len({a["provider"]["name"] for a in apis}),
        "openapi": sum(1 for a in apis if a.get("spec")),
        "operations": operation_count,
        "open": sum(1 for a in apis if a["access"] == "open"),
        "open_no_key": sum(1 for a in apis if a["access"] == "open" and a["auth"] == "none"),
        "harvested_auth_none": sum(1 for a in harvested if a["auth"] == "none"),
        "harvested_auth_unknown": sum(1 for a in harvested if a["auth"] == "unknown"),
    }


def _n(value: int) -> str:
    """Thousands with a space, as the rest of the README writes them (7 416)."""
    return f"{value:,}".replace(",", " ")


def readme_table(stats: dict[str, Any]) -> str:
    s = stats
    return "\n".join(
        [
            "| Source | Entries | Notes |",
            "|---|---|---|",
            f"| Felles datakatalog (Digdir) | {_n(s['catalogue'])} | Everything agencies have registered as a data service, with endpoints, specs, licences and keywords pulled over SPARQL. {_n(s['catalogue_also_curated'])} of them also have a curated entry, and {_n(s['catalogue_delisted'])} more are kept after leaving the catalogue |",
            f"| Curated YAML in `registry/curated/` | {_n(s['curated'])} | Brønnøysundregistrene, SSB, Entur, MET, Kartverket, Nav, Skatteetaten, Digdir, Altinn, Vegvesen, Norges Bank, Stortinget, NVE, Udir, FHI, Helsedirektoratet, Lovdata, Elhub, Sikt, NDLA, Nasjonalmuseet, Norid, bank and payment APIs (SpareBank 1, Vipps MobilePay, BankID, open banking aggregators), Tolletaten, Fiskeridirektoratet, Finanstilsynet, Vinmonopolet, Luftfartstilsynet, county and municipal map servers and more, each with access, auth, formats, docs and a `quick_start` that was run before it was committed |",
            f"| OpenAPI documents | {_n(s['openapi'])} APIs, {_n(s['operations'])} operations | Resolved behind `spec_url`, Swagger UI pages, springdoc configs and the catalogue's other description links; the Petstore sample that unconfigured Swagger UIs ship is filtered out |",
            f"| Auth from an anonymous call | {_n(s['harvested_auth_none'])} harvested entries | Felles datakatalog has no auth field; `norapi probe-auth` sets `none` where one anonymous call returns the service's own content (`registry/auth-review.yaml`). {_n(s['harvested_auth_unknown'])} harvested entries still say `unknown` |",
            "",
            f"{_n(s['apis'])} APIs from {_n(s['providers'])} providers in all, {_n(s['open_no_key'])} of them open with no key. Counted from the registry of {s['generated_at'][:10]} by `norapi readme-stats`.",
        ]
    )


def update_readme(path: Path, stats: dict[str, Any]) -> bool:
    """Replace the block between the stats markers. Returns whether the file changed."""
    text = path.read_text(encoding="utf-8")
    pattern = re.compile(re.escape(README_START) + r".*?" + re.escape(README_END), re.DOTALL)
    if not pattern.search(text):
        raise ValueError(f"{path} has no {README_START} ... {README_END} block")
    block = f"{README_START}\n{readme_table(stats)}\n{README_END}"
    new = pattern.sub(lambda _: block, text, count=1)
    if new == text:
        return False
    path.write_text(new, encoding="utf-8")
    return True
