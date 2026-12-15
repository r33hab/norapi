# ADR-0004: Host the site and the MCP server together on Railway, at norapi.no

Date: 2026-12-15. Status: accepted.

## Context

The site was static on GitHub Pages at r33hab.github.io/norapi, and the MCP server ran only
over stdio from a clone, so an AI assistant needed git, uv and the repository before it could
ask a question. The project now has its own domain, norapi.no. A remote MCP endpoint needs a
running process, which Pages cannot provide.

## Decision

- One Railway service runs `norapi serve`: a Starlette app that serves the generated site
  (with its 404 page, gzip, `Access-Control-Allow-Origin: *` as Pages sent, short cache
  lifetimes) and mounts the existing MCP tools at `/mcp` over streamable HTTP.
- The MCP endpoint is stateless with JSON responses: each request stands alone, so a restart or
  a second replica loses nothing. It is public and read-only, so it has no auth, and the
  DNS-rebinding host check (a guard for servers on localhost) is off.
- The image is built from the `Dockerfile` on every push to `main`. The site and the search
  index are generated inside the build, so the weekly harvest commit is also a deploy.
- The service runs in Railway's EU region: the server logs IP addresses, and the visitors are
  mostly in Norway.
- www.norapi.no answers with a 308 to norapi.no; the canonical URL in every page is norapi.no.
- GitHub Pages becomes a forwarding site once norapi.no answers (repository variable
  `NORAPI_MOVED`), so old links and search results lead to the new address. Pages cannot send
  a 301, so each page carries a canonical link and an instant refresh instead.

## Consequences

- The site is no longer static: a crashed process takes it down. The health check and the
  restart policy cover the common case; the content is still plain files a static host could
  serve if needed.
- Hosting has a monthly cost on Railway's usage plan instead of none.
- Service settings (health check, region, domains) live in Railway, recorded in
  `docs/hosting.md`, not in code.
- The stdio server (`norapi-mcp`) stays for local use and offline work.
