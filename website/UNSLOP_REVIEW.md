# Unslop review

Method: unslop by Damir Sokolovsky (github.com/heydamir/unslop), CC BY 4.0, read from the /ui copy (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`); scoring with `app/slop_check.md` (T1 to T18). This revision is fix round 1 (12 Dec 2026), after the copy was rebuilt from the 20-claim claims.json. The audit found light slop, so this was polish mode inside the existing direction. The earlier round's record is kept outside the site folder.

## Direction

- Product: a reproduction study page that re-checks a USENIX Security 2026 paper's prompt-leakage scores and lets a reader compare one prompt's scores against its own prompt and three other prompts from its file.
- Character: exact, dry, patient.
- World: a network capture log and a lab notebook: ordered host names, ruled lines, measured values with intervals.
- Moments: the domain trace strip with its score rail (hero and bench), the six-rail control chart, and the agreement dot strips in the limits section.
- Signature: the domain chips set in condensed Archivo on a ruled line, in the order the agent contacted them.

## Audit (signs.md), this round

- Copy: "wrong-trace" and "trace-attributable" implied a causal split the design does not identify; the hero asked about "the user's own trace" for benchmark prompts; the bench called a benchmark prompt "the user's prompt". All renamed.
- Copy: two headings had no thing in them ("Sensitivity checks on the headline advantage", "Limits of the mismatched-pair control"; copy-headings). A count now leads each.
- Layout: the laptop bench left a third of its screen empty after the trace panel (section-gaps FAIL at 1440); at 390 the control and files sections ran 2.04 to 2.08 screens, and the limits section showed the next heading.
- No new surface, colour, icon or motion sign.

## The nine passes

1. Spacing. No new values; every gap and padding still comes from 8, 16, 24, 32, 48, 64, 96 (72 for the desktop section foot). The fill problems were fixed with content, not with spacing: 40 trace chips on a laptop bench, 28 on a phone, and taller phone agreement strips (row 248, dot gap 9).
2. Color. Unchanged: one warm neutral ramp, one slate accent on the primary action, the matched-pair marks, the DD16 bar, the nav marker and focus.
3. Icons. Unchanged: six Lucide icons at 18 px, stroke 1.5, in the text colour.
4. Copy. Rebuilt from claims.json: the 50% share of the paper's 0.770 is gone; 0.384 of 0.718 (about 53%) within one scorer sits beside "the released scorer's floor on these pairs is unmeasured"; matched and mismatched pairs throughout; the rerun-verified 0.303 beside 0.334; three sensitivity checks labelled as written after the results; the development-informed label; 18 of 20 released scores at 0.8 before Spearman; the ordering result as a limitation; the DD16 interval that crosses zero under a heading that says the floor depends on the benchmark; the methods page cites the paper by title without its author list. /humanizer pass on the new copy (no dashes, no tell words, facts as in claims.json; slopscan 0 gating).
5. Type. Unchanged scale and weights; the new h3 uses the existing h3 size.
6. Layout. Same ten sections and order; each still one screen at 1440x900 (layout check: 900 px each) and one or two whole screens at 390 (control, bench, scores, files, limits and sources at two).
7. Details. Chart legends and the narrow chart labels now say matched and mismatched; the score table rows say "mismatched pair" and "Mismatched mean, 3 prompts".
8. Visuals. No new visual. The file chart's head now names the matched vs mismatched functional advantage, and the share card (public/share.png, rendered with og_image.mjs from design/og-card.html) says "mismatched-pair control".
9. Motion. Unchanged: one hero entrance, one counter moment, playback started by the visitor and skipped under reduced motion.

## Slop check

Screens scored: `.site-verify/screenshots/home/desktop-light-s04-control.png`, `desktop-light-s05-bench.png`, `desktop-dark-s07-files.png`, `desktop-dark-s08-limits.png`, `desktop-dark-s06-scores.png`, `mobile-light-fold.png` and `mobile-light-s04` to `s08`, the contact sheet, `qa/screenshots/phone-text-250.png` and `tablet-text-200.png`. Concept: a capture log of one prompt's domains, scored against its own prompt and three other prompts from its file.

Round 1 found two tells under 8: T12 (the causal wording and the user framing above, score 7) and T8 (the empty band under the laptop bench and the phone sections over two screens, score 7). Both were fixed (passes 1 and 4) and every tell re-scored in round 2.

| ID | Round 1 | Round 2 | Evidence | Fix applied or none needed |
|---|---|---|---|---|
| T1 concept | 8 | 8 | Trace chips, rails and the agreement strips come from the study's own data | none |
| T2 palette | 9 | 9 | Warm neutrals, slate accent; no banned look | none |
| T3 effects | 10 | 10 | No gradients, glows or glass | none |
| T4 accent sprawl | 8 | 8 | Accent on the primary button, matched-pair dots, one bar, nav marker | none |
| T5 hierarchy | 8 | 8 | The h1 leads the fold; each section leads with its h2 and one figure | none |
| T6 card kit | 8 | 8 | Four raised surfaces, none in a row of identical cards | none |
| T7 template layout | 8 | 8 | Left-aligned split hero; no centred stack | none |
| T8 spacing drift | 7 | 9 | The laptop trace panel now ends at about 770 of 900 px; phone sections at 1688 exactly; slop_scan finds no off-scale value | chip counts and phone strip height |
| T9 type noise | 8 | 8 | Sizes 13, 16, 20, 32, 50; three weights | none |
| T10 icons | 10 | 10 | One Lucide set at 18 px | none |
| T11 shape | 9 | 9 | Radius 8 and 4 | none |
| T12 copy | 7 | 8 | Plain labels with nouns and numbers; no causal or user framing left | renamed terms, counted headings |
| T13 platform | 9 | 9 | Targets 44 px; QA keyboard pass | none |
| T14 stock illustration | 10 | 10 | None | none |
| T15 decorative data | 9 | 9 | Each chart answers one question, one highlight colour | none |
| T16 happy path only | 8 | 8 | Loading, error with Retry, disabled pager, export status, methods page error | none |
| T17 motion | 9 | 9 | Entrance once, counter once, playback on request | none |
| T18 contrast and legibility | 9 | 9 | Measured pairs 4.5:1 and up in both themes (QA declared palette contrast); 200% and 250% text read cleanly | none |

Verdict: PASS (every tell 8 or more, no B tell under 8), after 2 rounds.

6-pillar audit (references/visual-audit.md scale, 1 to 4): copy 3, visuals 3, colour 4, type 3, spacing 3, experience 3.

## Self-check rows

- Reading measure: paragraphs capped at 62ch; the methods page at 72ch.
- Type floor: nothing under 13 px, SVG labels included.
- Hover is a bonus: every control works by click and keyboard.
- UI states: loading (`aria-busy`), error with Retry on both pages, disabled Previous with a reason, export success and failure lines; empty does not occur (20 cases always ship).
- Edge cases: 200% and 250% text, denied and corrupt storage, reduced motion, dark scheme, missing and corrupt data file (all in QA), a 90-domain trace and a long prompt on the bench.

## Final lines, in order, after the last fix

- slop_scan.py: `0 signs (0 gating *):` then `no mechanical slop found: still do the eye audit (spacing, alignment, template look)`
- verify.mjs: `[verify] PASS: 0 failures, 1 warnings` (the warning: sitemap.xml does not list /methods). Lighthouse mobile 98 and desktop 100 for performance, 100 for accessibility and best practices; SEO 66 is the stated noindex finding, floor lowered to 60. Built with the proposed SITE_URL https://trace-leakage-floor.pages.dev/ (proposed, not reserved). Lighthouse HTML reports moved to private/notes/lighthouse-audit/.
- taste gate: `GATE: PASS` (a fresh gate build armed on the final build, round 1, 17 WARN; TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 44 passed, 0 failed`

Not independently verified: a spoken screen-reader session and a usability test with people.

## Round after the clean reruns, 12 Dec 2026

Polish mode again (light slop): one section added, copy revised from the 25-claim claims.json, no new surface, colour, icon or motion.

### Direction (unchanged)

- Product: a reproduction study page that re-checks a USENIX Security 2026 paper's prompt-leakage scores and lets a reader compare one prompt's scores against its own prompt and other prompts from its file.
- Character: exact, dry, patient.
- World: a network capture log and a lab notebook: ordered host names, ruled lines, measured values with intervals.
- Moments: the domain trace strip with its score rail, the six-rail control chart, and now the calibration chart of eight released files.
- Signature: the domain chips in condensed Archivo on a ruled line, in the order the agent contacted them.

### Audit (signs.md), this round

- Copy: the reproduction note still said seeds 2 and 3 had no clean rerun; the methods page said the AMENDMENT-2 rerun had not finished and called the protocol's server "registered".
- Copy: C20, C21 and C24 sat inside a limit, under a heading about the control's limits, not their own setting; 0.374 and 0.534 were printed without intervals; C21's per-file range and the paper's 0.345 were missing.
- Details: on the bench rail at 1440 the labels "prompts 7, 11" and "prompt 17" overlapped.

### The nine passes

1. Spacing. No new values. The new chart rows are 48 px on a laptop and 60 px on a phone so the calibration section fills its screens; the reproduction copy was cut so that section is 1.36 phone screens (it was 1.52 and showed the next heading).
2. Color. Unchanged. The calibration chart reuses the ring (paper's scorer), slate (local matched) and graphite (local floor) marks of the bench rail; the reference line is graphite, dashed. Grounds re-alternate: calibration shelf, limits paper, sources shelf, closing paper.
3. Icons. Unchanged.
4. Copy. Reproduction note: the block B clean rerun 0.329 (0.251 to 0.407) inside 0.334 (0.260 to 0.408), 5 of 320 calls differed. New calibration section: C20, C24 and C21 with their intervals and the paper's 0.345 marked as a different scorer on an unreleased file. Fifth limit: 0.374 to 0.534 with the interval and "That value is model-based." Methods: block B and AMENDMENT-2 reruns, the incomplete first record (C25), "the package server named in the sealed protocol". /humanizer pass over the new sentences (two edits: a participle tail and a summative appositive); slopscan 0 tells.
5. Type. Unchanged scale and weights.
6. Layout. Eleven sections; each one screen at 1440x900; at 390 the calibration section takes two screens, the reproduction section one and a third.
7. Details. Bench rail labels that would overlap move up one line; the calibration reference label sits above the rows, not on the axis (it covered the 0.5 tick in the first build); on a phone the dashed line runs only through the marks.
8. Visuals. One new chart, drawn from results/runs/amend2-run1/analysis-1.json through data.json and checked by build/check_projection.py; only the floors C21 states are printed.
9. Motion. Unchanged.

### Slop check (app/slop_check.md)

Screens scored: /tmp section shots of the calibration, reproduction, limits, scores, files and sources sections at 1440 light, 390 light and 1440 dark (first and final build), `.site-verify/contact-sheet.jpg`, and crops of `qa/screenshots/tablet-text-200.png` and `phone-text-250.png`.

Round 1 (first build) found three tells under 8; each was fixed and every tell re-scored in round 2 on the final build.

| ID | Round 1 | Round 2 | Evidence | Fix applied or none needed |
|---|---|---|---|---|
| T1 concept | 8 | 8 | Every chart, the new one included, comes from the study's own results | none |
| T2 palette | 9 | 9 | Warm neutrals, slate accent, no banned look | none |
| T3 effects | 10 | 10 | No gradients, glows or glass | none |
| T4 accent sprawl | 8 | 8 | Slate on the primary button and matched marks only | none |
| T5 hierarchy | 8 | 8 | Each section leads with its h2 and one figure | none |
| T6 card kit | 8 | 8 | No new surface; the record panel now sits on the shelf | none |
| T7 template layout | 8 | 8 | Same split of text and figure | none |
| T8 spacing drift | 7 | 8 | First build: 318 px gap under the phone calibration section (+107% against the median) and a 1.52-screen reproduction section; final: taller phone rows, shorter copy, gate no open FAIL | rows 60 px, copy cut |
| T9 type noise | 8 | 8 | Sizes 13 to 50, three weights | none |
| T10 icons | 10 | 10 | Lucide only | none |
| T11 shape | 9 | 9 | Radius 8 and 4 | none |
| T12 copy | 7 | 8 | First build: stale "no clean rerun yet" style lines and calibration numbers under a limit; final: each claim under a heading naming its setting | copy pass 4 |
| T13 platform | 9 | 9 | QA keyboard and tap targets pass | none |
| T14 stock illustration | 10 | 10 | None | none |
| T15 decorative data | 9 | 9 | The new chart answers one question: does the floor move with the attack | none |
| T16 happy path only | 8 | 8 | Loading, error with Retry, disabled pager, export status | none |
| T17 motion | 9 | 9 | Entrance once, counter once, playback on request | none |
| T18 contrast and legibility | 7 | 8 | First build: the 0.345 label overprinted the 0.5 tick and the bench labels overlapped; final: both clear; 200% and 250% text read cleanly | label moves |

Verdict: PASS (every tell 8 or more, no B tell under 8), after 2 rounds.

6-pillar audit (1 to 4): copy 3, visuals 3, colour 4, type 3, spacing 3, experience 3.

### Self-check rows

- Reading measure: paragraphs capped at 62ch; methods at 72ch.
- Type floor: 13 px, SVG labels included.
- Hover is a bonus: every control works by click and keyboard.
- UI states: the new chart shows "Loading the chart" with aria-busy until data.json loads, and the page error box with Retry covers a failed load.
- Edge cases: 200% and 250% text, reduced motion, dark scheme, missing and corrupt data (QA).

### Final lines, in order, after the last fix (final build, SITE_URL https://trace-leakage-floor.pages.dev/)

- slop_scan.py: `0 signs (0 gating *):` then `no mechanical slop found: still do the eye audit (spacing, alignment, template look)`
- verify.mjs: `[verify] PASS: 0 failures, 1 warnings` (sitemap.xml does not list /methods); Lighthouse mobile perf 99, desktop 100, a11y 100, SEO 66 (noindex, floor lowered to 60). Lighthouse HTML moved to private/notes/lighthouse-audit/2026-12-12-reruns/.
- taste gate: `GATE: PASS` (round 2 of 3 after arming on this round's first build; 22 WARN; TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 44 passed, 0 failed`

Not independently verified: a spoken screen-reader session and a usability test with people.
