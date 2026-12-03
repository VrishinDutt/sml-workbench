# Public analytical companion

Read-only React interface to accepted saved evidence. This directory is an isolated Vite project with the same exact React, TypeScript and Vite versions as the local workbench. It reuses the accepted editorial stylesheet and March trace canvas/keyboard inspection component. It contains no backend, credential, academic roster or historical run access.

From this directory:

```sh
npm ci --no-audit --no-fund
npm run build
npm run preview -- --port 4173
```

Open `http://127.0.0.1:4173/` or `http://127.0.0.1:4173/?utm_source=chatgpt.com`.
Build: Node 22 or compatible Node with npm; current build tested on Node 26.13.1. Runtime: a modern browser; no environment variables or Java/Python/PostgreSQL. Python is only used for optional evidence preparation and engineering verification, never the Vercel build.

`public/evidence.json` is a committed deployment input, generated with `python3 public-companion/scripts/prepare.py` from the repository root. This verifies all eight source files against commit `733f846` before serializing them, preserves every saved numerical value without rounding and records source hashes, schemas, counts and transformation hash in `public/provenance.json`. Build validates the prepared evidence hash. Do not rerun the statistical engine. Display-only transformations: residual = actual − predicted, absolute error, deterministic 20-bin residual histograms, metric ordering, trace slicing and relative score bars. No fitted values are reconstructed.

The reused `src/accepted-style.css` is byte-identical to the accepted stylesheet. `src/TraceChart.tsx` is the accepted chart preamble/component with an export added; the API-dependent parent was omitted. `src/main.tsx` supplies only saved points. `src/style.css` supplies responsive/accessibility refinements. Canvas has exact keyboard-readable numeric output; charts have explanatory labels and histogram bins have an accessible table.

Deployment configuration: `vercel.json`; exact deployment and regression commands: [DEPLOYMENT.md](../release-control/DEPLOYMENT.md). Only `dist/` is public. Do not deploy the workbench repository root or the historical Docker hosting payload.

Browser acceptance is outstanding in this environment because the existing Playwright-managed Chromium executable is absent. No installed Chrome or browser download is used. The single-browser acceptance suite is `tests/browser.py`; screenshots and a production-bound payload receipt are produced when a managed browser is available.
