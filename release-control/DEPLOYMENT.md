# Static deployment preparation

Proposed Vercel Hobby project: `sml-statistical-modelling`. No project has been created, linked or deployed.

Exact current project root:
`/Users/vrishin_dutt/Documents/Academics/SML_Final/03_Application/repository/public-companion`

Eventual project root after repository consolidation:
`/Users/vrishin_dutt/Documents/Academics/GitHub/sml-workbench/public-companion`

Install: `npm ci --no-audit --no-fund`. Build: `npm run build`. Output: `dist`. Framework: Vite. Node: select 22.x on Vercel; exact package lock retained. Environment variables: none. No server functions, database, Python, Java, accounts, external fonts or analytics.

After human acceptance and source commit/push, run these commands yourself from the exact project root. Use a Hobby account; do not connect the repository root as the Vercel project root. Linking will create the proposed project if it does not exist; choose the intended personal scope when prompted. Commands were documented, not executed:

```sh
cd /Users/vrishin_dutt/Documents/Academics/SML_Final/03_Application/repository/public-companion
npm ci --no-audit --no-fund
npm run build
vercel login
vercel link --project sml-statistical-modelling
vercel deploy --prod --skip-domain
# Copy the deployment URL returned by the preceding command.
```

Regression test the staged production URL using one existing managed headless Chromium. Set `SML_TEST_PYTHON` to the provisioned interpreter containing Playwright. No browser installation commands are authorized by this task.

```sh
# From repository root; replace the literal URL with the returned deployment URL.
SML_TEST_PYTHON=/Users/vrishin_dutt/Documents/Academics/Semester_V/SML_Workbench/.venv/bin/python
"$SML_TEST_PYTHON" public-companion/tests/browser.py --url https://RETURNED-DEPLOYMENT.vercel.app --out /private/tmp/sml-production-browser.json
# Inspect desktop/mobile screenshots beside the receipt, then promote the same deployment.
vercel --cwd public-companion promote https://RETURNED-DEPLOYMENT.vercel.app
# Verify the canonical production URL too; this receipt is used for release finalization.
"$SML_TEST_PYTHON" public-companion/tests/browser.py --url https://sml-statistical-modelling.vercel.app --out /private/tmp/sml-production-browser.json
```

If that project alias is unavailable, use the canonical URL actually assigned by Vercel and record it in acceptance.json. Never claim the proposed alias exists before deployment. Query parameters do not select application state; the test visits both clean and ChatGPT `utm_source` URLs. Hash navigation stays within the static page. Unknown server paths return 404; there is no catch-all API or simulated success response.

Public output allowlist: `index.html`, `NOTICE.txt`, `evidence.json`, `provenance.json`, `assets/index-<content hash>.js`, `assets/index-<content hash>.css`. The JS contains React plus this companion only; CSS contains accepted editorial styling plus local refinements. Source upload is confined to this isolated directory; build caches, test receipts and Vercel local metadata are ignored. Prefer deploying the built output only if platform source-upload policy requires it: `vercel pull --yes --environment=production`, `vercel build --prod`, inspect `.vercel/output/static`, then `vercel deploy --prebuilt --prod --skip-domain`. Do not put acceptance receipts in public assets.

Local regression, from repository root:

```sh
npm --prefix public-companion run build
python3 release-control/verify_companion.py
python3 release-control/clean_build.py
python3 release-control/http_acceptance.py
# Start production preview in another terminal, then:
npm --prefix public-companion run preview -- --port 4173
# Use a separate terminal for this next command:
"$SML_TEST_PYTHON" public-companion/tests/browser.py --url http://127.0.0.1:4173
python3 release-control/protect.py after
```

Rollback: from the linked companion root, `vercel rollback` returns to the previous production deployment. Hobby supports only the immediately previous production deployment; preserve its URL and acceptance receipt before promotion. For the first deployment, there is no previous production release: remove its production alias in Vercel if withdrawal is necessary, or redeploy a previously accepted source state. After rollback, verify the production URL and use `vercel promote <accepted deployment URL>` to restore automatic production assignment when appropriate.

Primary references checked 2026-12-03: [CLI deployment](https://vercel.com/docs/cli/deploying-from-cli), [build configuration](https://vercel.com/docs/builds/configure-a-build), [Hobby rollback restriction](https://vercel.com/docs/cli/rollback).
