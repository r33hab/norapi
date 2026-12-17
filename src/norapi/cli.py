"""norapi: harvest, enrich, build, check, search, site, serve."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from norapi.authprobe import apply_review as apply_auth_review
from norapi.authprobe import load_review as load_auth_review
from norapi.build import REGISTRY_DIR, REGISTRY_JSON, attach_specs, write_registry
from norapi.categorise import categorise
from norapi.curated import (
    add_retained,
    apply_access_review,
    drop_retired,
    load_access_review,
    load_curated,
    load_retained,
    load_retired,
    merge,
)
from norapi.harvest import fdk, geonorge
from norapi.model import ApiEntry
from norapi.search import Registry

DEFAULT_RAW_DIR = Path("data/raw/fdk")
DEFAULT_SPEC_CACHE = Path("data/specs")
CURATED_DIR = REGISTRY_DIR / "curated"
AUTH_REVIEW = REGISTRY_DIR / "auth-review.yaml"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="norapi", description="Registry of Norwegian public APIs."
    )
    parser.add_argument("-v", "--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)

    harvest = commands.add_parser("harvest", help="pull the catalogue(s) into data/raw/")
    harvest.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)

    build = commands.add_parser(
        "build", help="merge curated + harvested (+ specs) into registry/registry.json"
    )
    build.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    build.add_argument("--curated-only", action="store_true", help="skip harvested entries")

    enrich = commands.add_parser(
        "enrich", help="fetch OpenAPI documents and write registry/specs.json + operations.json"
    )
    enrich.add_argument("--cache-dir", type=Path, default=DEFAULT_SPEC_CACHE)
    enrich.add_argument("--limit", type=int, help="only the first N entries with a spec")
    enrich.add_argument("--workers", type=int, default=8)
    enrich.add_argument("--refresh", action="store_true", help="ignore the cache")
    enrich.add_argument("--timeout", type=float, default=15.0)

    check = commands.add_parser(
        "check", help="probe docs, spec and endpoint URLs, store the status"
    )
    check.add_argument("--curated-only", action="store_true")
    check.add_argument("--limit", type=int)
    check.add_argument("--timeout", type=float, default=15.0)

    probe_auth = commands.add_parser(
        "probe-auth",
        help="call harvested entries with unknown auth anonymously -> registry/auth-review.yaml",
    )
    probe_auth.add_argument("--timeout", type=float, default=15.0)
    probe_auth.add_argument("--workers", type=int, default=8)

    samples = commands.add_parser(
        "samples", help="run the front page's example calls, store the answers in samples.json"
    )
    samples.add_argument("--timeout", type=float, default=15.0)

    search = commands.add_parser("search", help="full-text search")
    search.add_argument("query", nargs="?", default="")
    search.add_argument("--limit", type=int, default=10)
    search.add_argument("--access", choices=("open", "restricted", "non-public", "unknown"))
    search.add_argument("--auth")
    search.add_argument("--provider")
    search.add_argument("--format", dest="fmt")
    search.add_argument("--category")
    search.add_argument("--json", action="store_true")

    ops = commands.add_parser("ops", help="search operations (method + path) in indexed specs")
    ops.add_argument("query")
    ops.add_argument("--limit", type=int, default=20)
    ops.add_argument("--api")
    ops.add_argument("--json", action="store_true")

    show = commands.add_parser("show", help="print one entry")
    show.add_argument("id")

    site = commands.add_parser("site", help="generate the static site")
    site.add_argument("--out", type=Path, default=Path("_site"))
    site.add_argument("--base-url", default="https://norapi.no/")
    site.add_argument(
        "--canonical-url",
        metavar="URL",
        help="build a mirror: links stay on --base-url, canonical tags and sitemap point here",
    )

    serve = commands.add_parser("serve", help="serve the generated site and the MCP server (HTTP)")
    serve.add_argument("--site", type=Path, default=Path("_site"))
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    serve.add_argument(
        "--canonical-host",
        default=os.environ.get("NORAPI_CANONICAL_HOST"),
        help="redirect www.<host> here, for example norapi.no",
    )

    commands.add_parser("providers", help="providers with API counts")
    commands.add_parser("categories", help="categories with API counts")
    commands.add_parser("stats", help="registry summary")
    commands.add_parser("readme-stats", help="write the registry's counts into the README's table")
    return parser


def _load_entries() -> list[ApiEntry]:
    document = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    return [ApiEntry.from_dict(a) for a in document["apis"]]


def cmd_harvest(args: argparse.Namespace) -> int:
    snapshot = fdk.harvest(fdk.FdkClient(), args.raw_dir)
    print(f"fdk: {len(snapshot['hits'])} data services -> {args.raw_dir / 'fdk.json'}")
    records = geonorge.harvest(fdk.geonorge_uuids(snapshot), args.raw_dir)
    print(f"geonorge: {len(records)} access records -> {args.raw_dir / geonorge.SNAPSHOT}")
    return 0


def cmd_build(args: argparse.Namespace) -> int:
    from norapi.enrich import load_specs

    curated = load_curated(CURATED_DIR)
    harvested: list[ApiEntry] = []
    if not args.curated_only:
        snapshot_file = args.raw_dir / "fdk.json"
        if snapshot_file.exists():
            harvested = fdk.to_entries(
                fdk.load_snapshot(args.raw_dir), geonorge.load_snapshot(args.raw_dir)
            )
            apply_access_review(harvested, load_access_review(REGISTRY_DIR / "access-review.yaml"))
            harvested = drop_retired(harvested, load_retired(REGISTRY_DIR / "retired.yaml"))
            retained, checked = load_retained(REGISTRY_DIR / "retained.yaml")
            harvested = add_retained(harvested, retained, checked)
            apply_auth_review(harvested, load_auth_review(AUTH_REVIEW))
        else:
            print(
                f"no snapshot at {snapshot_file}; building from curated entries only",
                file=sys.stderr,
            )
    entries = merge(curated, harvested)
    # A retained (delisted) entry must never shadow a live one that shares its id.
    seen: dict[str, ApiEntry] = {}
    for entry in sorted(entries, key=lambda e: e.source.get("kind") == "fdk-delisted"):
        seen.setdefault(entry.id, entry)
    entries = list(seen.values())
    categorise(entries)
    # Keep link-check results and spec summaries from the previous registry.
    previous: dict[str, ApiEntry] = {}
    if REGISTRY_JSON.exists():
        previous = {e.id: e for e in _load_entries()}
    for entry in entries:
        old = previous.get(entry.id)
        if old and old.checks:
            entry.checks = old.checks
    attach_specs(entries, load_specs(REGISTRY_DIR))
    document = write_registry(entries)
    print(f"registry: {document['count']} APIs ({document['sources']}) -> {REGISTRY_JSON}")
    return 0


def cmd_enrich(args: argparse.Namespace) -> int:
    from norapi.enrich import SpecFetcher, enrich_entries, load_specs, write_enrichment

    entries = _load_entries()
    summaries, ops = enrich_entries(
        entries,
        cache_dir=args.cache_dir,
        fetcher=SpecFetcher(timeout=args.timeout),
        workers=args.workers,
        limit=args.limit,
        refresh=args.refresh,
    )
    if args.limit is not None:
        # A partial run refreshes the entries it touched and keeps everything else.
        from norapi.enrich import load_operations

        merged = load_specs(REGISTRY_DIR)
        merged.update(summaries)
        touched = set(summaries)
        kept = [op for op in load_operations(REGISTRY_DIR) if op["api_id"] not in touched]
        summaries, ops = merged, kept + ops
    write_enrichment(summaries, ops, REGISTRY_DIR)
    attach_specs(entries, summaries)
    write_registry(entries)
    print(f"enrich: {len(summaries)} specs resolved, {len(ops)} operations -> {REGISTRY_DIR}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    from norapi.check import check_entries

    entries = _load_entries()
    targets = [
        e
        for e in entries
        if not args.curated_only or e.source.get("kind", "").startswith("curated")
    ]
    checked = check_entries(targets, timeout=args.timeout, limit=args.limit)
    write_registry(entries)
    missing = [
        (e.id, name, probe.get("status") or probe.get("error"))
        for e in targets
        if e.checks
        for name, probe in e.checks.items()
        if isinstance(probe, dict) and probe.get("verdict") == "missing"
    ]
    print(
        f"checked {checked} entries; {len(missing)} links look missing (404, 410, 5xx, no answer)"
    )
    for api_id, name, status in missing:
        print(f"  {api_id}: {name} -> {status}")
    return 0


def cmd_probe_auth(args: argparse.Namespace) -> int:
    from collections import Counter

    from norapi.authprobe import probe_entries, write_review

    entries = _load_entries()
    # Re-probe what an earlier review settled too: the registry already carries its value.
    for entry in entries:
        if entry.source.get("auth_from") == "probe":
            entry.auth = "unknown"
    results = probe_entries(entries, timeout=args.timeout, workers=args.workers)
    write_review(results, AUTH_REVIEW)
    applied = apply_auth_review(entries, load_auth_review(AUTH_REVIEW))
    write_registry(entries)
    counts = Counter(r["auth"] for r in results)
    print(f"probe-auth: {len(results)} probed, {dict(counts)}; {applied} set -> {AUTH_REVIEW}")
    for observed, n in Counter(r["observed"].split(" (")[0] for r in results).most_common(12):
        print(f"  {n:4d}  {observed}")
    return 0


def cmd_samples(args: argparse.Namespace) -> int:
    from norapi.samples import SAMPLE_IDS, capture_samples

    out = REGISTRY_DIR / "samples.json"
    kept = capture_samples(_load_entries(), out, timeout=args.timeout)
    print(f"samples: {kept} of {len(SAMPLE_IDS)} calls stored -> {out}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    registry = Registry.open()
    results = registry.search(
        args.query,
        limit=args.limit,
        access=args.access,
        provider=args.provider,
        fmt=args.fmt,
        category=args.category,
        auth=args.auth,
    )
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return 0
    if not results:
        print("no matches")
        return 1
    for api in results:
        badges = [api["access"]]
        if api["auth"] != "unknown":
            badges.append(f"auth: {api['auth']}")
        if api.get("formats"):
            badges.append(", ".join(api["formats"][:3]))
        if api.get("spec"):
            badges.append(f"{api['spec'].get('operations', 0)} ops")
        print(f"{api['id']}")
        print(f"  {api['title']}  [{api['provider']['name']}]  ({'; '.join(badges)})")
        if api.get("summary"):
            print(f"  {api['summary']}")
        link = api.get("docs_url") or api.get("spec_url") or (api.get("endpoints") or [None])[0]
        if link:
            print(f"  {link}")
    return 0


def cmd_ops(args: argparse.Namespace) -> int:
    registry = Registry.open()
    results = registry.search_operations(args.query, limit=args.limit, api_id=args.api)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return 0
    if not results:
        print("no matches")
        return 1
    for op in results:
        print(f"{op['method']:7s} {op['path']}")
        print(f"        {op['summary'] or op['description'] or ''}")
        print(f"        {op['api_title']} [{op['provider']}]  id={op['api_id']}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    registry = Registry.open()
    api = registry.get(args.id)
    if api is None:
        print(f"no entry with id {args.id}", file=sys.stderr)
        return 1
    api["operations"] = registry.operations_for(args.id)
    print(json.dumps(api, ensure_ascii=False, indent=1))
    return 0


def cmd_site(args: argparse.Namespace) -> int:
    from norapi.site import generate_site

    written = generate_site(
        REGISTRY_DIR, args.out, base_url=args.base_url, canonical_url=args.canonical_url
    )
    print(f"site: {written} files -> {args.out}")
    return 0


def cmd_readme_stats(args: argparse.Namespace) -> int:
    from norapi.stats import registry_stats, update_readme

    registry = json.loads(REGISTRY_JSON.read_text(encoding="utf-8"))
    operations_file = REGISTRY_DIR / "operations.json"
    operation_count = (
        len(json.loads(operations_file.read_text(encoding="utf-8")).get("operations", []))
        if operations_file.exists()
        else 0
    )
    readme = REGISTRY_DIR.parent / "README.md"
    changed = update_readme(readme, registry_stats(registry, operation_count))
    print(f"readme: {'updated' if changed else 'unchanged'} -> {readme}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from norapi.serve import run

    run(args.site, args.host, args.port, args.canonical_host)
    return 0


def cmd_providers(args: argparse.Namespace) -> int:
    for row in Registry.open().providers():
        print(f"{row['apis']:5d}  {row['name']}")
    return 0


def cmd_categories(args: argparse.Namespace) -> int:
    for row in Registry.open().categories():
        print(f"{row['apis']:5d}  {row['id']:28s} {row['label']}")
    return 0


def cmd_stats(args: argparse.Namespace) -> int:
    print(json.dumps(Registry.open().stats(), ensure_ascii=False, indent=1))
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    if not args.verbose:  # one line per request is noise outside debugging
        logging.getLogger("httpx").setLevel(logging.WARNING)
    handlers = {
        "harvest": cmd_harvest,
        "build": cmd_build,
        "enrich": cmd_enrich,
        "check": cmd_check,
        "samples": cmd_samples,
        "probe-auth": cmd_probe_auth,
        "search": cmd_search,
        "ops": cmd_ops,
        "show": cmd_show,
        "site": cmd_site,
        "readme-stats": cmd_readme_stats,
        "serve": cmd_serve,
        "providers": cmd_providers,
        "categories": cmd_categories,
        "stats": cmd_stats,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
