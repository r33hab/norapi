import pytest
from starlette.testclient import TestClient

from norapi.serve import create_app

MCP_HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "MCP-Protocol-Version": "2025-06-18",
}


@pytest.fixture
def client(tmp_path):
    site = tmp_path / "_site"
    (site / "bidra").mkdir(parents=True)
    (site / "assets").mkdir()
    (site / "index.html").write_text("<h1>norapi</h1>")
    (site / "bidra" / "index.html").write_text("<h1>bidra</h1>")
    (site / "404.html").write_text("<h1>finnes ikke</h1>")
    (site / "registry.json").write_text('{"count": 0}')
    (site / "assets" / "style.css").write_text("body{}")
    with TestClient(create_app(site, canonical_host="norapi.no")) as test_client:
        yield test_client


def test_static_site_with_404_page(client):
    assert client.get("/").text == "<h1>norapi</h1>"
    assert client.get("/bidra/").text == "<h1>bidra</h1>"
    missing = client.get("/finnes/ikke")
    assert missing.status_code == 404
    assert "finnes ikke" in missing.text


def test_directory_without_slash_redirects(client):
    response = client.get("/bidra", follow_redirects=False)
    assert response.status_code in (307, 308)
    assert response.headers["location"].endswith("/bidra/")


def test_static_headers_keep_cors_and_cache(client):
    data = client.get("/registry.json")
    assert data.headers["access-control-allow-origin"] == "*"
    assert data.headers["cache-control"] == "public, max-age=300"
    assert client.get("/assets/style.css").headers["cache-control"] == "public, max-age=86400"


def test_large_static_files_are_gzipped(client, tmp_path):
    (tmp_path / "_site" / "big.json").write_text('{"x": "' + "a" * 5000 + '"}')
    response = client.get("/big.json", headers={"accept-encoding": "gzip"})
    assert response.headers["content-encoding"] == "gzip"


def test_www_redirects_to_canonical_host(client):
    response = client.get(
        "/bidra/?q=vær", headers={"host": "www.norapi.no"}, follow_redirects=False
    )
    assert response.status_code == 308
    assert response.headers["location"].startswith("https://norapi.no/bidra/?q=")


def test_healthz(client):
    assert client.get("/healthz").text == "ok"


def test_mcp_over_http_lists_the_tools(client):
    response = client.post(
        "/mcp",
        headers=MCP_HEADERS,
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
    )
    assert response.status_code == 200
    names = {tool["name"] for tool in response.json()["result"]["tools"]}
    assert names == {
        "search_apis",
        "search_operations",
        "get_api",
        "list_providers",
        "list_categories",
    }
    assert "access-control-allow-origin" not in response.headers


def test_missing_site_fails_early(tmp_path):
    with pytest.raises(FileNotFoundError):
        create_app(tmp_path / "nowhere")


def test_mcp_limits_are_capped():
    from norapi.mcp_server import MAX_APIS, MAX_OPERATIONS, search_apis, search_operations

    assert len(search_apis("kommune", limit=100_000)) <= MAX_APIS
    assert len(search_operations("get", limit=100_000)) <= MAX_OPERATIONS
    assert len(search_apis("kommune", limit=-5)) <= 1
