# Taste review

Kit: tasteskill 2.5.1 (the /ui copy, `site/taste/`), kind tech, category "Trace leakage reproduction study", main action "Compare a case". This revision is fix round 1 (12 Dec 2026). The earlier builds passed on 12 Dec (round 3); the copy rebuild of this round got its own gate builds, armed with `gate.mjs --start dist/index.html --root dist --kind tech --category "Trace leakage reproduction study" --primary "Compare a case"`.

## Gate result

`GATE: PASS` ("gate: no open FAIL", 17 WARN, not blocking), on a fresh gate build armed on the final build after verify.mjs, round 1 of 3. No waivers were filed and no kit file was edited. GATE: OPEN was not needed, so no house rule is listed as open.

The fix-round build before it took three gate rounds:

| Round | Result | What it found | Fix |
|---|---|---|---|
| 1 | GATE: FAIL 6 | At 390: hero 862 px past the 844 fold; control and files sections 2.07 and 2.08 screens; the limits section showing the next heading; two oversized section gaps (bench and scores under-filled) | Shorter hero question and fact line; trimmed control and files copy; limits takes two phone screens; 32 phone chips; longer partner prompts on the phone |
| 2 | GATE: FAIL 2 | At 390: bench 2.06 and files 2.04 screens | 28 phone chips; phone file chart rows 46 px; one shorter files sentence |
| 3 | GATE: PASS | 17 WARN | none |

Before the gate, the full `taste.sh check` flagged two headings with no thing in them (copy-headings) and an empty band under the laptop bench (section-gaps, +73%); a count now leads each heading and the laptop bench shows 40 chips. The layout check after the fixes: every section 900 px at 1440x900, no findings at 1440 and 390.

## WARNs kept, with reasons

| Check | Why it stays |
|---|---|
| cut-text, scroll-reveal on the counter row | The dealt counter-rolls moment clips its digit strips by design while it rolls; the checker reads it mid-roll. The figures rest on the real values. |
| no-visual (control at one width, sources) | The control section's chart sits beside or under the text depending on width; the sources section carries the required method, licence and evidence statements beside the case record fragment. |
| button-styles (metric tabs), copy-buttons ("Previous prompt") | The tabs are an APG tablist, not buttons of a third style; the pager labels name the prompt they move to. |
| section-gaps, proximity, cta, fold-cut | Section heights follow the research content; each section holds its claim, its interval and its limit together, and the hero's saved case runs to the fold on a phone. |
| copy-length (control section) | The control section states the setup difference, the floor, the within-scorer share, the released scorer's unmeasured floor and the sensitivity checks together, as the sensitive-finding framing requires. |
| visual-caption | The chart heads name the setting and the measure of each chart (axis and condition), which a research chart needs. |
| photo-credit | The page has no photographs; the word comes from a domain name in a trace. |
| copy-footer-signoff (copy-lint) | The flagged line is the required "[historical development credit omitted from this public copy]" |

## Not checked by the gate

The full check at 820 and 768 (tablet, upright) still lists section-height, hero-screen and one-section FAILs: between 640 and 1023 px the sections grow with their content instead of snapping to whole screens. The full check run of this round timed out after its consistency pass (595 s cap, one Chrome at a time), so its layout, shoot and perf steps did not run; the layout check was run on its own at 1440x900 and 390x844 (no findings), and verify.mjs covered tablet and phone screenshots and Lighthouse.

The hero deal was `triptych`; it was adapted to a split with a still saved case, because playback on this site must be started by the visitor, finite and pausable (UI-SPEC.md). The palette and type came from palette.py and fonts.md.

## Round after AMENDMENT-2, 12 Dec 2026

Copy change in the limits section and on the methods page only. Gate armed fresh on dist/index.html (tech): round 1 FAIL 1 (screen-height, limits section 2.01 screens at 390); the limit was shortened; round 2 GATE: PASS, 19 WARN of the kinds listed above, no waivers. After the SITE_URL rebuild the gate was armed again: GATE: PASS. QA PASS 44 of 44; verify.mjs PASS 0 failures, 1 warning (sitemap.xml does not list /methods; it lists methods.html), Lighthouse mobile perf 99, desktop 100, a11y 100, SEO 66 (noindex). The desktop and phone screenshots of the limits section were opened and read cleanly.

## Round after the clean reruns, 12 Dec 2026

New calibration section, reproduction and limits copy from the 25-claim claims.json, bench rail label fix. Gate armed with `gate.mjs --start dist/index.html --root dist --kind tech --category "Trace leakage reproduction study" --primary "Compare a case"` on this round's first build.

| Round | Result | What it found | Fix |
|---|---|---|---|
| 1 | GATE: FAIL 2 | At 390: 318 px between the calibration and limits sections (+107% against the median gap); the reproduction section 1.52 screens, so 174 px of the control section showed in its second frame | Phone calibration chart rows 60 px; reproduction copy cut to 1.36 screens |
| 2 | GATE: PASS | 22 WARN of the kinds listed above (counter cut-text and scroll-reveal, sources no-visual, tablist button style, pager copy, footer sign-off), no waivers | none |

`taste.sh check` (full) ran before round 1: copy-lint 0 FAIL, 1 WARN (the required "Built by" line); the consistency pass hit the 600 s cap again (exit 124), so its layout, shoot and perf steps did not run in this round; verify.mjs covered phone, tablet and desktop screenshots and Lighthouse, and section shots at 1440 light, 390 light and 1440 dark were read before and after the fixes. GATE: OPEN was not needed, so no house rule is listed as open.
