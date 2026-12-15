UV ?= uv

.PHONY: setup lint test harvest build enrich check probe-auth samples refresh search site serve serve-app brand mcp clean

setup:
	$(UV) sync

lint:
	$(UV) run ruff check src tests

test:
	$(UV) run pytest -q

harvest:          ## pull Felles datakatalog into data/raw/fdk/
	$(UV) run norapi harvest

build:            ## curated + harvested -> registry/registry.json, llms.txt, search index
	$(UV) run norapi build

enrich:           ## fetch OpenAPI documents, index their operations
	$(UV) run norapi enrich

check:            ## probe docs/spec/endpoint URLs of the curated entries
	$(UV) run norapi check --curated-only

probe-auth:       ## call harvested entries with unknown auth anonymously -> registry/auth-review.yaml
	$(UV) run norapi probe-auth

samples:          ## run the front page's example calls, store the answers
	$(UV) run norapi samples

refresh: harvest build enrich check samples  ## the weekly run, by hand

search:           ## make search Q="kjøretøy"
	$(UV) run norapi search "$(Q)"

site:             ## generate the static site into _site/
	$(UV) run norapi site --out _site

serve: site       ## generate with a local base URL and serve on :8000
	$(UV) run norapi site --out _site --base-url http://127.0.0.1:8000/
	cd _site && python3 -m http.server 8000

serve-app: site   ## the hosted setup: site + MCP over HTTP (/mcp) on :8000
	$(UV) run norapi site --out _site --base-url http://127.0.0.1:8000/
	$(UV) run norapi serve --site _site

brand:            ## render logo, icons and share image from site/brand/ (needs Chrome; CHROME=path)
	python3 site/brand/render.py

mcp:              ## run the MCP server over stdio (for a client to attach)
	$(UV) run norapi-mcp

clean:
	rm -rf data _site registry/.index.sqlite registry/.index.tmp
