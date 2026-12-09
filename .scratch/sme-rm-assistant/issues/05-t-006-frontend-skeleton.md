# 05: T-006 Frontend skeleton

**Task:** T-006 · **Track:** track-a · **Source:** [`specs/tasks.md`](../../../specs/tasks.md#t-006-p-frontend-skeleton)

**Delivers:** NFR-007, FR-110 (scaffold), NFR-001 (frontend)

**Blocked by:** None (can start immediately); already done: T-001

**Status:** ready-for-agent

## What to build

- Vite, React, TypeScript, Tailwind, shadcn/ui and react-router, with pnpm through Corepack.
- Wire up TanStack Query and react-i18next (`en`, `ar` stubs).
- App shell: CBD logo stored in `public/brand/`, navigation, a persistent "Prototype: synthetic data" badge, the language switch (sets `dir`/`lang`), and the user-menu placeholder.
- Dockerfile with `deps`, `build`, `nginx` (proxying `/api`) and `test` stages. Add the `frontend` service to Compose.

## Acceptance criteria

- [ ] `make up` serves the shell at `:8080` with no requests to the internet (checked in the browser's network tab), and the language switch mirrors the layout.
