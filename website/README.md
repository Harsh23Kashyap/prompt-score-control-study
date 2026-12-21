# website

The study's site: the question and the paper's result first, the reproduction row, the mismatched-pair control, a case bench for the 20 headline prompts (play a domain trace, switch between six scores, see the three mismatched partners, export a case record), a calibration on eight released files where the released score varies, limits and disclosures, plus `methods.html` with the full methods, licences and every claim. Vite 7 and TypeScript, self-hosted fonts, no runtime requests beyond its own files.

- `index.html`, `methods.html`, `404.html`, `src/`: markup, styles and scripts. `src/main.ts` drives the bench, `src/playback.ts` the finite trace playback (reduced motion and hidden-tab pause), `src/export.ts` the case record.
- `build/`: the data projection from validated results and its check (see `build/README.md`).
- `tools/check_export.py`: checks an exported case record against the shipped data.
- `public/assets/`: six tasteskill files copied unchanged (MIT), listed in `../THIRD_PARTY_NOTICES.md`.
- `UI-SPEC.md`, `TASTE_REVIEW.md`, `UNSLOP_REVIEW.md`, `palette.json`, `design-entry.json`: the design record.
- `qa.config.json`: the steps the QA harness drives.

Commands, from this folder:

```
npm ci
npm run build      # projects results into public/data.json, then writes dist/
npm run check      # every field in dist/data.json against claims.json and results/
npm run preview    # serves dist/ on 127.0.0.1
```

Environment variables read by `vite.config.ts`: `SITE_BASE` (base path, default `./`) and `SITE_URL` (public address; when set, the build writes an absolute og:image URL and `sitemap.xml`). The page carries `noindex`.

Public build: set `SITE_URL` to the deployed origin before `npm run build`. The release retains the original noindex/robots policy. Saved scoring results are unchanged.
