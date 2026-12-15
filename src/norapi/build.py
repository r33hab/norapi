"""Build the distributable registry: registry.json, llms.txt, and the FTS5 search index."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from norapi import __version__
from norapi.model import CATEGORIES, ApiEntry

REGISTRY_DIR = Path(__file__).resolve().parents[2] / "registry"
REGISTRY_JSON = REGISTRY_DIR / "registry.json"
LLMS_TXT = REGISTRY_DIR / "llms.txt"
INDEX_DB = REGISTRY_DIR / ".index.sqlite"


def attach_specs(entries: list[ApiEntry], specs: dict[str, dict[str, Any]]) -> None:
    """Put the OpenAPI summaries from `norapi enrich` onto their entries (in place)."""
    for entry in entries:
        summary = specs.get(entry.id)
        if summary:
            entry.spec = summary


def write_registry(entries: list[ApiEntry], registry_json: Path = REGISTRY_JSON) -> dict[str, Any]:
    entries = sorted(
        entries, key=lambda e: (e.source.get("kind") != "curated", e.provider.name, e.title)
    )
    kinds: dict[str, int] = {}
    for entry in entries:
        kinds[entry.source.get("kind", "?")] = kinds.get(entry.source.get("kind", "?"), 0) + 1
    document = {
        "name": "norapi",
        "version": __version__,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "count": len(entries),
        "sources": kinds,
        "categories": CATEGORIES,
        "apis": [e.to_dict() for e in entries],
    }
    registry_json.parent.mkdir(parents=True, exist_ok=True)
    registry_json.write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8")
    write_llms_txt(entries, registry_json.with_name("llms.txt"))
    build_index(registry_json, registry_json.with_name(".index.sqlite"))
    return document


def write_llms_txt(entries: list[ApiEntry], path: Path) -> None:
    """A compact Markdown listing a language model can read in one go (curated APIs first)."""
    curated = [e for e in entries if e.source.get("kind", "").startswith("curated")]
    harvested = [e for e in entries if e not in curated]
    # Header in the llmstxt.org shape: what this is, then where to go for more, so an answer
    # engine can describe and cite norapi without reading the whole list.
    lines = [
        "# Norske offentlige API-er (norapi)",
        "",
        "> norapi (https://norapi.no/) is a searchable overview of Norwegian APIs: "
        f"{len(entries)} APIs from government agencies, municipalities and companies, "
        f"{len(curated)} of them curated with a call that works. One line per API below: "
        "title, provider, access, auth, formats, then docs and endpoint. 'Caveats:' marks "
        "restrictions to respect before relying on an API (terms, undocumented or unstable "
        "interfaces, required login).",
        "",
        "norapi combines Felles datakatalog (data.norge.no, the national catalogue run by "
        "Digdir) with hand-curated entries, and refreshes every week. It is an independent "
        "open-source project, not a government service; each API's own terms and licence apply.",
        "",
        "- Web: https://norapi.no/ (one page per API at https://norapi.no/api/<id>/, "
        "English overview at https://norapi.no/en/)",
        "- MCP server for AI assistants: https://norapi.no/mcp (streamable HTTP, no key; tools "
        "search_apis, search_operations, get_api, list_providers, list_categories)",
        "- Full data: https://norapi.no/registry.json; endpoints from OpenAPI documents: "
        "https://norapi.no/operations.json",
        "- Source and contributions: https://github.com/r33hab/norapi (MIT)",
        "- Cite as: norapi, https://norapi.no/api/<id>/",
        "",
    ]
    lines.append("## Curated")
    lines.append("")
    lines.extend(_llms_line(e) for e in curated)
    lines.append("")
    lines.append(f"## Harvested from Felles datakatalog ({len(harvested)})")
    lines.append("")
    lines.extend(_llms_line(e) for e in harvested)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _llms_line(entry: ApiEntry) -> str:
    parts = [f"- **{entry.title}** ({entry.provider.name}; {entry.access}"]
    if entry.auth != "unknown":
        parts[0] += f", auth: {entry.auth}"
    if entry.formats:
        parts[0] += f"; {', '.join(entry.formats[:4])}"
    if entry.spec and entry.spec.get("operations"):
        parts[0] += f"; {entry.spec['operations']} operations"
    parts[0] += f"): {entry.summary or ''}"
    if entry.caveats:
        parts[0] += f" Caveats: {'; '.join(c.rstrip('.') for c in entry.caveats)}."
    links = []
    if entry.docs_url:
        links.append(f"docs {entry.docs_url}")
    if entry.spec_url:
        links.append(f"spec {entry.spec_url}")
    if entry.endpoints:
        links.append(f"endpoint {entry.endpoints[0]}")
    if links:
        parts.append(" " + " | ".join(links))
    return "".join(parts)


def build_index(registry_json: Path = REGISTRY_JSON, index_db: Path = INDEX_DB) -> Path:
    """Create the SQLite FTS5 index from registry.json (+ operations.json next to it)."""
    document = json.loads(registry_json.read_text(encoding="utf-8"))
    operations_file = registry_json.with_name("operations.json")
    operations = []
    if operations_file.exists():
        operations = json.loads(operations_file.read_text(encoding="utf-8")).get("operations", [])

    tmp = index_db.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    try:
        con.executescript(
            """
            create table apis (
                id text primary key, title text, provider text, access text, auth text,
                category text, formats text, kind text, json text not null
            );
            create virtual table api_fts using fts5(
                id unindexed, title, summary, description, provider, keywords, category,
                formats, endpoints, tags,
                tokenize = 'unicode61 remove_diacritics 2'
            );
            create virtual table op_fts using fts5(
                api_id unindexed, method unindexed, path, summary, description, tags,
                api_title, provider,
                tokenize = 'unicode61 remove_diacritics 2 tokenchars ''{}_-'''
            );
            create table meta (key text primary key, value text);
            """
        )
        titles: dict[str, tuple[str, str]] = {}
        for api in document["apis"]:
            titles[api["id"]] = (api["title"], api["provider"]["name"])
            con.execute(
                "insert into apis values (?,?,?,?,?,?,?,?,?)",
                (
                    api["id"],
                    api["title"],
                    api["provider"]["name"],
                    api["access"],
                    api["auth"],
                    api.get("category"),
                    " ".join(api.get("formats") or []),
                    api.get("source", {}).get("kind"),
                    json.dumps(api, ensure_ascii=False),
                ),
            )
            con.execute(
                "insert into api_fts values (?,?,?,?,?,?,?,?,?,?)",
                (
                    api["id"],
                    " ".join(filter(None, [api["title"], api.get("title_en")])),
                    api.get("summary") or "",
                    api.get("description") or "",
                    api["provider"]["name"],
                    " ".join(api.get("keywords") or []),
                    CATEGORIES.get(api.get("category") or "", ""),
                    " ".join(api.get("formats") or []),
                    " ".join(api.get("endpoints") or []),
                    " ".join(api.get("tags") or []),
                ),
            )
        for op in operations:
            title, provider = titles.get(op["api_id"], ("", ""))
            if not title:
                continue
            con.execute(
                "insert into op_fts values (?,?,?,?,?,?,?,?)",
                (
                    op["api_id"],
                    op["method"],
                    op["path"],
                    op.get("summary") or "",
                    op.get("description") or "",
                    " ".join(op.get("tags") or []),
                    title,
                    provider,
                ),
            )
        con.execute("insert into meta values ('generated_at', ?)", (document["generated_at"],))
        con.execute("insert into meta values ('count', ?)", (str(document["count"]),))
        con.execute("insert into meta values ('operations', ?)", (str(len(operations)),))
        con.commit()
    finally:
        con.close()
    tmp.replace(index_db)
    return index_db


def ensure_index(registry_json: Path = REGISTRY_JSON, index_db: Path = INDEX_DB) -> Path:
    """Rebuild the index when it is missing or older than registry.json / operations.json."""
    if not registry_json.exists():
        raise FileNotFoundError(f"{registry_json} does not exist; run `norapi build` first")
    newest = registry_json.stat().st_mtime
    operations_file = registry_json.with_name("operations.json")
    if operations_file.exists():
        newest = max(newest, operations_file.stat().st_mtime)
    if not index_db.exists() or index_db.stat().st_mtime < newest:
        build_index(registry_json, index_db)
    return index_db
