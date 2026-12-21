# UI design contract: prompt leakage re-scored

Written before markup, 9 Dec 2026. Site mode on the Vite and TypeScript starter: no /ui single-file infra, the system cursor, fonts self-hosted through @fontsource.

## Audience and job

- Reader: a security and ML researcher who knows the paper, reading on a laptop first and a phone second. Second reader: an admissions reader who skims the first screen.
- The page's one job: show what the paper measured, that its headline numbers re-average exactly from the released files, and how the leakage score behaves when the trace belongs to another user, then let the reader check one prompt by hand.
- Main action: "Compare a case" (opens the case bench). Second action: "See the control" (the wrong-trace section).
- LOCAL_STATUS.json marks the wrong-trace result as sensitive, so the first screen leads with the question, the paper's result and our exact replay. The floor sits in its own section, headed by its setting, and is framed as a difference in setup.

## Token plan, pass 1

Colour (light / dark), from `python3 $UI/resources/palette.py "#6d8bb0" --neutral-hue warm`:

| Name | Light | Dark | Job |
|---|---|---|---|
| paper | #fcfaf8 | #17130f | page ground |
| shelf | #f6f3f0 | #24201b | alternate section ground, inputs |
| ink | #17130f | #fcfaf8 | text, hairline base |
| graphite | #605a53 | #aaa39d | muted text, wrong-trace marks |
| signal slate | #6d8bb0 | #8da8ca | the true-trace mark, primary button fill, focus ring |
| slate link | #465f7d | #8da8ca | text links |
| rule | #e9e5e1 | #332e29 | hairlines, chart grid |

Contrast (palette.py report and `website/palette.json`): ink on paper 17.75:1 both themes; graphite on paper 6.54:1 light, 7.42:1 dark; slate link on paper 6.32:1 light and 5.95:1 on shelf, 7.56:1 dark; ink label on the slate button 5.25:1 light, 7.56:1 dark; slate ring on paper 3.38:1 light, 7.56:1 dark. The accent is never body text in light mode (3.38:1); links use slate link.

Type: Archivo (variable, wdth 62 to 125) for headings, numbers, labels and the domain chips set at 82% width; Source Serif 4 for reading text. Two families, three weights in all: 400 and 500 Archivo, 400 Source Serif 4 (italic only for quotes from the paper).

Layout: a capture log. Each section is a reading column on the left (at most 62ch) and an evidence object on the right that the text is about, on one 12-column grid inside a 1200px wrap; left-aligned throughout, the split line at column 8 (7 + 5) on desktop, one column under 900px.

```
+--------------------------------------------------------------------------+
| Prompt leakage re-scored      Paper  Reproduction  Control  Bench  Sources|
+--------------------------------------------------------------------------+
| h1 Reproducing prompt leakage     |  [trace strip: case, 12 chips, +78]  |
|    from research agents           |  own prompt  o---------------        |
| question (2 sentences)            |  3 others    . . .                   |
| paper / replay / control facts    |                                      |
| [Compare a case] See the control  |                                      |
+-----------------------------------+--------------------------------------+
| What the paper measured  (shelf)  |  observer > attacker > 3 scorers     |
| Reproduction: 36 . 120 . 80 (counter row)  | 4 headline means             |
| Wrong-trace control, local scorer |  6 rails: true dot, floor dot + CI   |
| Case bench: select, play trace, metric tabs, rail, table, export        |
| Limits and unrun  | Methods, evidence, sources and licences (details)    |
| footer: two required lines, credits                                     |
+--------------------------------------------------------------------------+
```

Signature (from the research object itself): the domain trace strip. One prompt's domains in the order the agent contacted them, as an observer on the wire would log them, set as small condensed chips on a ruled line; under it a 0 to 1 rail where the reconstruction's score against its own prompt is a filled slate dot and its scores against three other users' prompts are graphite dots. The strip appears in the hero (the saved example) and drives the case bench, where Play reveals the domains one at a time.

## Pass 2: critique against the defaults

- Colour. First thought was a cream ground with a serif and a rust accent: that is AI look 1, revised to a warm white (#fcfaf8, not #f4f1ea) with a cool slate accent and a sans heading face. A cyan network-monitor accent was rejected (banned neon cyan, and look 2 on a dark ground). The registry left only greys and a few muted hues at CIEDE2000 15 or more from the 20 newest sites and the other UMass site; slate #6d8bb0 is 17.8 away from the nearest.
- Type. Inter or a mono for domains would be the default; mono labels are part of look 5. Domains use Archivo at 82% width instead, which keeps them narrow without the terminal look.
- Layout. A centred hero with a big number and three stat cards is the default hero and look 4. Revised: left-aligned question, the replay as a sentence with its denominator, and the evidence object on the right. No card grid anywhere; sections part by ground change and space.
- Template chrome (look 5): no eyebrows, no tracked capitals, no arrow glyphs on links, no middle-dot meta lines.
- Broadsheet (look 3): hairlines are used only inside tables and the chart, never as section dividers, and the radius is 8px on controls, not zero.
- Removed one accessory before building: a dotted network background behind the hero. The strip already says "network".

## Spacing and type scale

- Spacing only from 8, 16, 24, 32, 48, 64, 96. Section padding 96 top and bottom on desktop, 64 on a phone; heading to content 24; paragraph gap 16; table cell padding 8 by 16; control padding 8 by 16.
- Type scale 1.25 from 16: 13 (chip and table labels), 16 (body at line height 1.6), 20 (lead, card titles), 25 (h3), 32 (h2), 40 (h1 on a phone), 50 (h1 on desktop). Line heights: headings 1.15, body 1.6, labels 1.3.

## Components and states

| Surface | Loading | Empty | Error | Success | Disabled |
|---|---|---|---|---|---|
| Whole app | `#status` "Loading saved results", `aria-busy="true"` | n/a: 20 cases always ship | "The saved results could not be loaded" with Retry | `#app[data-ready]`, status "Saved results loaded" | n/a |
| Case select | disabled until data loads | n/a | covered by the app error | the bench redraws in place | Previous on case 1, Next on case 20 (`disabled` plus a visible reason in the hint) |
| Trace playback | n/a | n/a | n/a | "Shown 90 of 90 domains" | Play hidden under reduced motion, all domains shown |
| Metric tabs | n/a | n/a | n/a | rail and table highlight the metric | none |
| Export | n/a | n/a | "The download did not start" status line | "Saved trace-leakage-case-01-func.json" | none |

Controls are 44px high, focus is a 3px slate ring with a 2px offset, hover is a colour step, never a lift on non-links. Metric tabs follow the APG tablist pattern (one tab stop, arrow keys). The case picker is a native `<select>` so it works at 250% text and on every screen reader.

## Motion

- The hero enters once on load (taste kit `data-enter`, about 1.1 s), resting under reduced motion.
- One dealt moment (`moments.mjs pick --page tech`: counter-rolls) on the reproduction row: 36, 120 and 80 roll once when the row comes on screen, then rest on the real figures; under reduced motion and on a phone the figures stand.
- Trace playback is started by the visitor, finite (one pass over the case's domains, 120 ms a domain), pausable, stops when the tab is hidden, and is skipped under reduced motion.
- Nothing else moves by itself. Links draw an underline on hover; buttons step one colour.

## Copy tone

Technical and dry. Sentences 8 to 20 words, numbers with their denominators and intervals, the setting named in every heading. No virtue words, no metaphors in headings, buttons are a verb and an object. The study's own limits sit next to the claim they limit.

## References and the decision each informed

From general knowledge of these sites; none was visited or copied in this session.

1. Wireshark's packet list: ordered rows of hosts read left to right; informed the trace strip as an ordered capture, not a word cloud.
2. Our World in Data dot-range charts: one row per series, two marks on a shared axis, the source line under the chart; informed the six-rail control chart.
3. Distill.pub articles: a reading column beside the figure it explains; informed the 7 + 5 split.
4. The paper's Table 2: the order of the metrics (SBERT, judge, then the OBELS dimensions); the chart and the bench keep that order.
5. USENIX artifact appendices: provenance stated as commit, file and hash; informed the evidence disclosure and the export record.

## Copywriting contract

| Element | Copy |
|---|---|
| Primary action | Compare a case |
| Secondary action | See the control |
| Export | Download the case record |
| Error | The saved results could not be loaded. Check the connection, then press Retry. |
| Redaction note | Prompts and domains come from the authors' MIT dataset; checked for email addresses, phone numbers and full personal names before publishing (see the count on the bench). |

## Revision, 12 Dec 2026: one section per screen

Written before the markup changes of this round. The token plan, type, palette and signature above stay; the page architecture changes so that every section is one screen at 1440x900 and one or two whole screens on a phone, and nothing changes a section's height after load (the taste kit's house rules 3 and 4).

Two first-screen directions were rendered on 10 Dec (`.taste-skill/directions/a-*.png` and `b-*.png`): A, the split hero with the question, three facts and the saved case beside them; B, the dealt product hero with the saved case across the wrap under a short head row. A is kept: B drops the three facts the first screen must carry, and its stage scales the rail's 13px labels up to about 20px.

```
+--------------------------------------------------------------------------+
| hero      h1, question, 3 facts, 2 actions   |  saved case: chips + rail |
| paper     reading column + 3 steps           |  pipeline diagram         |
| replay    3 counters (moment) + checks line                               |
| control   setup, floor, controls, ordering   |  six-rail dot chart       |
| bench     picker, prompt, redaction note     |  trace panel: play, chips |
| scores    metric tabs across the top                                      |
|           rail + score table                 |  3 partners, draws, export|
| files     pooled + DD16 lines                |  file chart + DD16 bars   |
| limits    4 limits + scorer agreement        |  agreement dot strips     |
| sources   replicated / extended / bench / licences | case record fields  |
| close     h2, line, main action; link columns; two footer lines           |
+--------------------------------------------------------------------------+
```

- The bench is split into two one-screen sections: the prompt and its trace, then its scores and the download. The score table shows only the chosen metric's column when its container is under 640px.
- Every `<details>` disclosure left the study page. The full methods, evidence files, licences and every claim moved to `methods.html`, linked from the sources section and listed in the sitemap; the study page keeps a two-sentence statement of each.
- A new data visual in the limits section: the functional score of each headline prompt's true pair under the paper's scorer and the local scorer, one dot per prompt, equal values stacked, the mean marked. It shows why the per-prompt agreement is weak without a new number.
- On a phone the header stays fixed like the desktop one, the hero type steps down one level, and the saved case shows two chips and its rail, so the hero ends on the first screen.

Critique of the revision against the defaults: splitting into more screens risks the template rhythm of "heading, two lines, a card" in every section. Each section still holds a different kind of object (a diagram, counters, a dot chart, a live bench, a table with tabs, two charts, dot strips, a key and value record), and no two neighbours share a layout. No cards were added; the only raised surfaces are the saved case, the trace panel, the score panel and the record.

## Revision, 12 Dec 2026, fix round 1: wording and new claims

Written before the markup edits of this round. Tokens, type, palette, signature, wireframe and section order stay as above; only copy, chart labels and two fill values change.

- Terms: "matched pair" and "mismatched pairs" replace "true pair" and "wrong-trace pairs" in the copy, chart legends, the score table and the case record line, and "matched vs mismatched advantage" replaces "trace-attributable". The share of the paper's 0.770 is gone; the control section states 0.384 of the matched-pair 0.718 (about 53%) within the local scorer, with the released scorer's floor unmeasured in the same sentence.
- New content, each under a heading that names its setting: three sensitivity checks under the headline-file control (labelled as written after the results); the seed 1 rerun value 0.303 beside 0.334 in the reproduction section; the 540 planned, 16 excluded, 524 analysed count with the six-file view; the DD16 heading now says the floor depends on the benchmark; five limits (scorer, partner design, development-informed headline, the failed ordering check as a limitation, the running calibration); the agreement line reports 18 of 20 released scores at 0.8 before Spearman.
- Fill: the laptop bench shows 40 trace chips (24 before) and the phone bench 28, so neither screen is half empty; the phone agreement strips are taller so the limits section fills its two phone screens.

Critique against the defaults: more words per screen push the page toward a report. The added text sits in the reading column only, every section keeps its one figure, and no card, badge or callout box was added to hold the new numbers.

## Revision, 12 Dec 2026, after AMENDMENT-2 finished

- The fifth limit no longer says the calibration is running. It now reads: the released scorer's floor is predicted, not measured; on 8 released files the local scorer tracks it (C20: Spearman 0.549, 95% interval 0.404 to 0.670), and the fitted line maps the local floor of 0.374 (C21) to 0.534 (C22). The first, longer wording made the phone limits section 2.01 screens (taste gate FAIL screen-height at 390); the shorter one passes.
- methods.html: the amendment paragraph describes AMENDMENT-2's design, the failed first validation and AMENDMENT-3; the evidence list adds the AMENDMENT-2 analysis and its three validation records. The claims list on that page now shows 23 claims from data.json.
- build/project_data.py skips a failed validation record only when results/validation-disposition.json names a passing record that supersedes it and an existing amendment; an AMENDMENT-2 record must name a producer analysis that exists in its run directory.

## Revision, 12 Dec 2026, after the clean reruns

Written before the markup edits of this round. Tokens, type and the signature stay; one section is added.

- New section "Calibration on 8 released SESSION14 files where the released score varies" (`#calibration`), between the six-file view and the limits, so C20, C21 and C24 sit under a heading that names their setting instead of inside a limit. Its figure is drawn from `results/runs/amend2-run1/analysis-1.json` through data.json: one row per released file with the paper's matched score (ring, as on the bench rail), the local matched score (slate) and the local mismatched-pair floor with its 95% interval (graphite), a pooled-floor row, and a dashed line at the paper's 0.345 for 2% visibility. Only the values C21 states are printed (lowest, highest and pooled floor).
- Grounds re-alternate: calibration on the shelf, limits on paper, sources on the shelf, the closing on paper.
- The reproduction note reports the block B clean rerun (C14) instead of "no clean rerun yet"; the fifth limit gives the model-based 0.534 with its interval (C22); methods.html adds the block B and AMENDMENT-2 reruns (C24, C25) and their evidence files, and drops "registered".
- Bench rail: a mismatched-pair label that would overlap its neighbour moves up one line (the "prompts 7, 11" and "prompt 17" overlap at 1440).

Critique against the defaults: a ninth section risks a report layout. It keeps the split of text and one figure that every section uses, adds no card or callout, and its chart reuses the ring, slate and graphite marks the reader already met on the bench.
