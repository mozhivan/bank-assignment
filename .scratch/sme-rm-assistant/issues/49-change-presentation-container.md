# 49: Serve the presentation from its own small container, and print its link after `up`

**Task:** change request (user, 2026-12-10) · **Track:** change · **Source:** [`specs/plan.md`](../../../specs/plan.md) §3, §9.1, §9.2; [`README.md`](../../../README.md)

**Delivers:** plan §3 (layout), §9.1 (Compose services) and §9.2 (commands) as amended; FR-140 kept; README "Presentation" section

**Blocked by:** none

**Status:** done

## Why

- Today the presentation is one file, `presentation/index.html`, that the user opens from disk. `make up` doesn't mention it.
- Its links to the spec, plan, ADRs, glossary and logs are relative (`../specs/plan.md`, `../docs/adr/`…).
- Opened from disk, the browser shows those files as raw text or a folder listing, depending on the browser.

## What to build

- **A `presentation` Compose service:**
  - It uses `nginx:1.30.8-alpine`, the same base as the frontend, with no build step.
  - It mounts these read-only, at the same relative layout so every `../` link keeps working: `presentation/`, `docs/`, `specs/`, `logs/` and `GLOSSARY.md`. The future `presentation/assets/` screenshots (P-09) are covered by the same mount.
  - Nothing else from the repo is served: no `prototype/`, `.env` or `.git`.
- **nginx config:**
  - `/` redirects to `/presentation/`.
  - `.md` files are served as `text/plain; charset=utf-8`, so they open readable in the browser.
  - `autoindex` is on for `/docs/adr/` and the other linked folders.
  - The config lives in a small file in the repo, for example `presentation/nginx.conf`, and is not served.
- **Port:** `PRESENTATION_HOST_PORT`, default `8090`, documented in `.env.example` and plan §9.3. It has a health check like the other services.
- **Profiles:** `app`, so `make up` starts it, plus its own `presentation` profile.
- **New command:** `python scripts/dev.py presentation` starts only the presentation, without building or seeding the app, and prints its link. Add it to `make`, `pnpm` and `dev.mjs` with the other commands. `down` stops it too.
- **`up` output:** `up` prints the presentation link with the other URLs: `Presentation  http://localhost:8090`.
- **README:**
  - The deliverables list and a short "See the presentation" section describe both ways to see it:
    1. **Container:** after `make up`, or alone with `make presentation`, open http://localhost:8090. The spec, ADR and log links open in the browser.
    2. **From disk:** open `presentation/index.html` directly. It works the same, but the links to repo files open as raw files or folder listings.
  - Both ways need an internet connection, because the slides load Tailwind, Mermaid, Chart.js and highlight.js from CDNs.
  - The URL table lists the presentation.
- **Plan:** §3's layout, §9.1's service table, §9.2's command list and §9.3's settings are updated. Log the choice of mounting rather than copying into an image.

## Out of scope

- Making the presentation work offline by vendoring its CDN scripts. If the user wants it, that's a separate ticket.
- Changing the slides' content.

## Acceptance criteria

- [x] After `make up`, the printed URLs include the presentation, and http://localhost:8090 shows the slides.
- [x] In the browser, a link to `specs/plan.md`, one ADR, the ADR folder and `GLOSSARY.md` each open readable from the container. `/prototype/`, `/.env` and `/.git/` return 404.
- [x] `python scripts/dev.py presentation` (and `make presentation`) starts only that container and prints its link. `down` stops it.
- [x] The image is the small nginx alpine image, with no build. `docker compose config` is valid, and `make test` and CI still pass.
- [x] README describes both ways, plan §3 and §9 match what was built, and the log has the CHOICE and MILESTONE entries.

## Human checks

None.

## Comments

**2026-12-10, Claude:** `absolute_redirect off` was needed so that redirects keep the host port. The PROBLEM entry in the log explains it. All 16 of the slides' links were checked in Chrome from the container.
