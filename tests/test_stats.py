import json

import pytest
from test_site import _registry_dir

from norapi.site import generate_site
from norapi.stats import README_END, README_START, registry_stats, update_readme


def _api(kind, access="open", auth="none", spec=None, provider="Kartverket"):
    return {
        "source": {"kind": kind},
        "access": access,
        "auth": auth,
        "spec": spec,
        "provider": {"name": provider},
    }


REGISTRY = {
    "generated_at": "2026-12-15T04:00:00+00:00",
    "apis": [
        _api("curated", spec={"url": "x"}),
        _api("curated+fdk", provider="SSB"),
        _api("fdk", access="restricted", auth="maskinporten"),
        _api("fdk", auth="unknown", provider="SSB"),
        _api("fdk-delisted", provider="Nav"),
    ],
}


def test_counts_split_curated_catalogue_and_access():
    s = registry_stats(REGISTRY, operation_count=42)

    assert s["apis"] == 5
    assert s["curated"] == 2, "curated and curated+fdk"
    assert s["catalogue"] == 3, "fdk and curated+fdk, not the delisted one"
    assert s["catalogue_also_curated"] == 1 and s["catalogue_delisted"] == 1
    assert s["providers"] == 3
    assert s["openapi"] == 1 and s["operations"] == 42
    assert s["open"] == 4 and s["open_no_key"] == 3
    assert s["harvested_auth_none"] == 2 and s["harvested_auth_unknown"] == 1
    assert s["generated_at"] == "2026-12-15T04:00:00+00:00"


def test_readme_block_is_rewritten_and_the_rest_kept(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(f"# norapi\n\n{README_START}\nold table\n{README_END}\n\nAfter.\n")
    stats = registry_stats(REGISTRY, operation_count=7416)

    assert update_readme(readme, stats) is True
    text = readme.read_text()
    assert "old table" not in text
    assert text.startswith("# norapi\n\n") and text.endswith("\n\nAfter.\n")
    assert "| OpenAPI documents | 1 APIs, 7 416 operations |" in text
    assert "registry of 2026-12-15" in text
    assert update_readme(readme, stats) is False, "a second run changes nothing"


def test_readme_without_markers_is_an_error(tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text("# norapi\n")
    with pytest.raises(ValueError):
        update_readme(readme, registry_stats(REGISTRY, operation_count=0))


def test_site_publishes_stats_json(tmp_path, fixtures, snapshot):
    registry_dir = _registry_dir(tmp_path, fixtures, snapshot)
    out = tmp_path / "_site"
    generate_site(registry_dir, out, base_url="https://example.invalid/norapi/")

    stats = json.loads((out / "stats.json").read_text())
    registry = json.loads((registry_dir / "registry.json").read_text())
    assert stats["apis"] == len(registry["apis"])
    assert stats["operations"] == 2
    assert stats["generated_at"] == registry["generated_at"]
