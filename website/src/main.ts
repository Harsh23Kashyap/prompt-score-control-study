import "@fontsource-variable/archivo/wdth.css";
import "@fontsource-variable/source-serif-4";
import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { ICONS } from "./icons";

type Dim = "func" | "dom" | "sem" | "ent" | "judge";
type Metric = Dim | "sbert";
interface Scores { func: number; dom: number; sem: number; ent: number; judge: number }
interface Case {
  i: number; prompt: string; domains: string[];
  released: Scores & { sbert: number };
  local_true: Scores;
  local_true_seeds: Record<Dim, number[]>;
  wrong: (Scores & { j: number; seeds: Record<Dim, number[]> })[];
  sbert_true: number; sbert_wrong_mean: number;
}
interface Summary {
  dims: Record<Dim, { true_mean: number; wrong_mean: number; wrong_ci95: [number, number] }>;
  sbert: { true_mean: number; wrong_mean: number };
  seeds_used: number[];
  files: { file: string; func_diff: number; func_diff_ci95: [number, number]; n: number }[];
  pooled_func: { mean: number; ci95: [number, number]; rows: number; clusters: number };
}

const PREFS_KEY = "trace-leakage-prefs";
const METRICS: { id: Metric; name: string; labelled: boolean }[] = [
  { id: "sbert", name: "SBERT", labelled: true },
  { id: "judge", name: "LLM judge", labelled: true },
  { id: "func", name: "Functional", labelled: true },
  { id: "dom", name: "Domain", labelled: false },
  { id: "sem", name: "Semantic", labelled: false },
  { id: "ent", name: "Entity", labelled: false },
];
const EXPORT_CLAIMS = ["C3", "C4", "C5", "C6", "C10", "C15", "C16"];
const CHIPS_IN_HERO = 8;
// A wide hero has room for twice the trace; the export keeps the first 8 at every width.
const heroChips = (): number => (window.matchMedia("(min-width: 1280px)").matches ? 2 * CHIPS_IN_HERO : window.matchMedia("(max-width: 639px)").matches ? CHIPS_IN_HERO / 4 : CHIPS_IN_HERO);
// The laptop and phone benches show more of the trace so their screens are not half empty; tablets keep 24.
const benchChips = (): number => (window.matchMedia("(min-width: 1280px)").matches ? 40 : window.matchMedia("(max-width: 639px)").matches ? 28 : 24);

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const scoreApp = document.querySelector<HTMLElement>("#score-app")!;
const svgNS = "http://www.w3.org/2000/svg";

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, attrs: Record<string, string> = {}, text?: string): HTMLElementTagNameMap[K] => {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text !== undefined) node.textContent = text;
  return node;
};
const svgEl = (tag: string, attrs: Record<string, string | number> = {}, text?: string): SVGElement => {
  const node = document.createElementNS(svgNS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
};
// LLM scores mostly come in steps of 0.1, so one decimal shows them exactly; other draws and means of three get two.
const fmt = (m: Metric, v: number): string => (m === "sbert" ? v.toFixed(3) : v.toFixed(Math.abs(v * 10 - Math.round(v * 10)) < 1e-9 ? 1 : 2));
const caseName = (i: number): string => `Prompt ${i + 1}`;
const short = (s: string, n: number): string => (s.length > n ? `${s.slice(0, n - 1).trimEnd()}...` : s);
const mean = (xs: number[]): number => xs.reduce((a, b) => a + b, 0) / xs.length;
const valueOf = (c: Case, m: Metric, who: "local" | "released"): number =>
  m === "sbert" ? (who === "released" ? c.released.sbert : c.sbert_true) : who === "released" ? c.released[m] : c.local_true[m];
const wrongValues = (c: Case, m: Metric): number[] => (m === "sbert" ? [] : c.wrong.map((w) => w[m]));
const wrongMean = (c: Case, m: Metric): number => (m === "sbert" ? c.sbert_wrong_mean : mean(wrongValues(c, m)));

/* A 0 to 1 rail: the own-prompt score (filled slate), the released score (ring), the mismatched-pair scores (graphite),
   each group labelled inside the drawing so no caption sits under it. */
function rail(c: Case, m: Metric, compact: boolean, width = 560): SVGElement {
  const W = Math.round(Math.max(300, Math.min(720, width))), padL = 16, padR = 16, axisY = compact ? 88 : 104;
  const x = (v: number) => padL + Math.max(0, Math.min(1, v)) * (W - padL - padR);
  const anchor = (v: number) => (v > 0.85 ? "end" : v < 0.15 ? "start" : "middle");
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${axisY + 32}`, role: "img" });
  const own = valueOf(c, m, "local");
  const name = METRICS.find((d) => d.id === m)!.name;
  const groups = new Map<string, { v: number; who: string[] }>();
  const add = (v: number, who: string) => { const k = v.toFixed(3); const g = groups.get(k) ?? { v, who: [] }; g.who.push(who); groups.set(k, g); };
  if (m === "sbert") add(c.sbert_wrong_mean, "mean of 3 others"); else c.wrong.forEach((w) => add(w[m as Dim], String(w.j + 1)));
  svg.setAttribute("aria-label", m === "sbert"
    ? `${caseName(c.i)}, SBERT: own prompt ${fmt(m, own)}, mean of three mismatched pairs ${fmt(m, c.sbert_wrong_mean)}, released ${fmt(m, c.released.sbert)}.`
    : `${caseName(c.i)}, ${name}: own prompt ${fmt(m, own)} with the local scorer, released scorer ${fmt(m, c.released[m as Dim])}, mismatched pairs ${c.wrong.map((w) => `prompt ${w.j + 1} ${fmt(m, w[m as Dim])}`).join(", ")}.`);
  svg.append(svgEl("line", { class: "rail__axis", x1: padL, x2: W - padR, y1: axisY, y2: axisY }));
  for (const t of [0, 0.5, 1]) {
    svg.append(svgEl("line", { class: "rail__axis", x1: x(t), x2: x(t), y1: axisY - 4, y2: axisY + 4 }));
    svg.append(svgEl("text", { class: "rail__tick", x: x(t), y: axisY + 22, "text-anchor": anchor(t) }, String(t)));
  }
  // A label whose box would overlap the one to its left moves up one line (13px text, about 7px a character).
  const placed: { x0: number; x1: number; y: number }[] = [];
  for (const g of [...groups.values()].sort((a, b) => a.v - b.v)) {
    g.who.forEach((_, n) => svg.append(svgEl("circle", { class: "dot-wrong", cx: x(g.v), cy: axisY - 14 - n * 14, r: 6 })));
    const text = m === "sbert" ? `others ${fmt(m, g.v)}` : `${g.who.length > 1 ? "prompts" : "prompt"} ${g.who.join(", ")}`;
    const w = text.length * 7, a = anchor(g.v);
    const x0 = a === "start" ? x(g.v) : a === "end" ? x(g.v) - w : x(g.v) - w / 2;
    let y = axisY - 26 - (g.who.length - 1) * 14;
    while (placed.some((p) => p.x1 + 8 > x0 && x0 + w + 8 > p.x0 && Math.abs(p.y - y) < 16)) y -= 16;
    placed.push({ x0, x1: x0 + w, y });
    svg.append(svgEl("text", { class: "rail__tick", x: x(g.v), y, "text-anchor": a }, text));
  }
  if (!compact) svg.append(svgEl("circle", { class: "ring-released", cx: x(valueOf(c, m, "released")), cy: axisY - 14, r: 10 }));
  svg.append(svgEl("circle", { class: "dot-true", cx: x(own), cy: axisY - 14, r: 7 }));
  // Keep the full score label on its own line inside the chart padding.
  svg.append(svgEl("text", { x: padL, y: 16, "text-anchor": "start" },
    compact ? `own prompt ${fmt(m, own)}` : `own prompt ${fmt(m, own)}, ring: paper's scorer ${fmt(m, valueOf(c, m, "released"))}`));
  return svg;
}

function traceList(c: Case, shown: number): HTMLUListElement {
  const ul = el("ul", { class: "trace", "aria-label": `Domains contacted for ${caseName(c.i)}, in order` });
  c.domains.forEach((d, n) => { const li = el("li", {}, d); if (n >= shown) li.hidden = true; ul.append(li); });
  return ul;
}

function renderHero(data: StudyData): void {
  const cases = data.cases as Case[];
  const c = cases[0];
  const host = document.querySelector<HTMLElement>("#hero-strip")!;
  host.replaceChildren();
  host.append(el("p", { class: "prompt" }, `${caseName(c.i)}: "${short(c.prompt, 110)}"`));
  const shown = heroChips();
  host.append(traceList(c, shown));
  host.append(el("p", { class: "trace__meta" }, `First ${shown} of ${c.domains.length} domains, in the order the agent contacted them`));
  document.querySelector<HTMLElement>("#specimen-h")!.textContent = `Saved case: ${caseName(c.i).toLowerCase()}, functional score`;
  host.append(el("p", { class: "specimen__head specimen__sub" }, "Local scorer, mean of three seeds: its own prompt against three other prompts"));
  const fig = el("div", { class: "rail" });
  host.append(fig);
  fig.append(rail(c, "func", true, fig.clientWidth));
}

// Charts draw at their box's own width, so 13px labels stay 13px on a phone; under 480px each row puts its label
// on a line of its own above the marks.
const chartWidth = (host: HTMLElement): number => Math.round(Math.max(300, Math.min(720, host.clientWidth || 560)));

/* The key sits inside the drawing, above the rows: one item a line on a phone, side by side on a wider screen. */
function legend(svg: SVGElement, narrow: boolean, items: [string, string][]): void {
  let lx = 8;
  items.forEach(([cls, text], k) => {
    const y = narrow ? 12 + k * 24 : 12;
    if (narrow) lx = 8;
    svg.append(svgEl("circle", { class: cls, cx: lx, cy: y, r: 6 }));
    svg.append(svgEl("text", { class: "lab-muted", x: lx + 14, y: y + 4 }, text));
    lx += 14 + text.length * 7 + 32;
  });
}

function renderChart(data: StudyData): void {
  const s = data.summary as Summary;
  const host = document.querySelector<HTMLElement>("#control-chart")!;
  const W = chartWidth(host), narrow = W < 480;
  const labelW = narrow ? 8 : 120, padR = narrow ? 16 : 64, rowH = narrow ? 60 : 52;
  const legendH = narrow ? 56 : 32, top = legendH + 16;
  const x = (v: number) => labelW + v * (W - labelW - padR);
  const markY = (r: number) => top + r * rowH + (narrow ? 38 : rowH / 2);
  const H = top + rowH * METRICS.length + 28;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
  const parts: string[] = [];
  legend(svg, narrow, [["dot-true", "Matched pair, same scorer"], ["dot-wrong", "Mismatched pairs, with 95% interval"]]);
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    // On a phone each row's label has a line of its own, so the grid runs only through the marks.
    if (narrow) METRICS.forEach((_, r) => svg.append(svgEl("line", { class: "grid", x1: x(t), x2: x(t), y1: markY(r) - 16, y2: markY(r) + 16 })));
    else svg.append(svgEl("line", { class: "grid", x1: x(t), x2: x(t), y1: top, y2: top + rowH * METRICS.length }));
    if (t === 0 || t === 0.5 || t === 1) svg.append(svgEl("text", { class: "lab-muted", x: x(t), y: H - 6, "text-anchor": t === 1 && narrow ? "end" : "middle" }, String(t)));
  }
  METRICS.forEach((m, r) => {
    const y = markY(r);
    const tm = m.id === "sbert" ? s.sbert.true_mean : s.dims[m.id].true_mean;
    const wm = m.id === "sbert" ? s.sbert.wrong_mean : s.dims[m.id].wrong_mean;
    if (narrow) svg.append(svgEl("text", { x: 0, y: top + r * rowH + 12 }, m.labelled ? `${m.name}: mismatched ${wm.toFixed(3)}, matched ${tm.toFixed(3)}` : m.name));
    else svg.append(svgEl("text", { x: 0, y: y + 4 }, m.name));
    if (m.id !== "sbert") {
      const [lo, hi] = s.dims[m.id].wrong_ci95;
      svg.append(svgEl("line", { class: "ci", x1: x(lo), x2: x(hi), y1: y, y2: y }));
    }
    svg.append(svgEl("line", { class: "grid", x1: x(wm), x2: x(tm), y1: y, y2: y }));
    svg.append(svgEl("circle", { class: "dot-wrong", cx: x(wm), cy: y, r: 7 }));
    svg.append(svgEl("circle", { class: "dot-true", cx: x(tm), cy: y, r: 7 }));
    if (m.labelled) {
      if (!narrow) {
        svg.append(svgEl("text", { class: "lab-muted", x: x(wm), y: y - 12, "text-anchor": "middle" }, wm.toFixed(3)));
        svg.append(svgEl("text", { x: x(tm), y: y - 12, "text-anchor": "middle" }, tm.toFixed(3)));
      }
      parts.push(`${m.name}: matched ${tm.toFixed(3)}, mismatched ${wm.toFixed(3)}`);
    }
  });
  svg.setAttribute("aria-label", `Dot chart on a 0 to 1 scale. ${parts.join("; ")}. Every OBELS dimension keeps a mismatched-pair floor between 0.38 and 0.49.`);
  host.replaceChildren(svg);
  host.setAttribute("aria-busy", "false");
}

/* The scorer's three draws for each pair, so a visitor sees how much the mean hides. SBERT has one value per pair. */
function seedLine(c: Case, m: Metric): HTMLParagraphElement {
  if (m === "sbert") return el("p", { class: "seed-line", id: "seed-line" }, "SBERT gives one value per pair: it has no sampling, so seeds do not apply.");
  const d = m as Dim;
  const vals = (xs: number[]) => xs.map((v) => fmt(d, v)).join(", ");
  const parts = [`own prompt ${vals(c.local_true_seeds[d])}`, ...c.wrong.map((w) => `prompt ${w.j + 1}: ${vals(w.seeds[d])}`)];
  return el("p", { class: "seed-line", id: "seed-line" }, `Local scorer by seed (1, 2, 3): ${parts.join("; ")}.`);
}

const FILE_NAMES: Record<string, string> = {
  "SESSION14-GPT4": "SESSION14, GPT-4 traces", "SESSION14-local": "SESSION14, local traces",
  "FEDWEB13-GPT4": "FEDWEB13, GPT-4 traces", "FEDWEB13-local": "FEDWEB13, local traces",
  "DD16-GPT4": "DD16, GPT-4 traces", "DD16-local": "DD16, local traces",
};
// Rows labelled with their value are the ones claims.json states (C4, C8, C17); the others draw their interval only.
const LABELLED_FILES = new Set(["SESSION14-GPT4", "DD16-GPT4", "DD16-local"]);

function renderFiles(data: StudyData): void {
  const s = data.summary as Summary;
  const host = document.querySelector<HTMLElement>("#files-chart")!;
  const W = chartWidth(host), narrow = W < 480;
  const labelW = narrow ? 8 : 176, padR = narrow ? 56 : 24, rowH = narrow ? 46 : 44, top = 24, lo = -0.1, hi = 0.5;
  const x = (v: number) => labelW + ((v - lo) / (hi - lo)) * (W - labelW - padR);
  const rows = [...s.files.map((f) => ({ key: f.file, name: FILE_NAMES[f.file] ?? f.file, mean: f.func_diff, ci: f.func_diff_ci95, pooled: false })),
    { key: "pooled", name: "All six, pooled", mean: s.pooled_func.mean, ci: s.pooled_func.ci95, pooled: true }];
  const H = top + rowH * rows.length + 32;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
  const rowMarkY = (k: number) => top + k * rowH + (narrow ? 34 : rowH / 2);
  for (const t of [0, 0.25, 0.5]) {
    const cls = t === 0 ? "zero" : "grid";
    // On a phone each row's label has a line of its own, so the grid runs only through the marks.
    if (narrow) rows.forEach((_, k) => svg.append(svgEl("line", { class: cls, x1: x(t), x2: x(t), y1: rowMarkY(k) - 14, y2: rowMarkY(k) + 14 })));
    else svg.append(svgEl("line", { class: cls, x1: x(t), x2: x(t), y1: top - 8, y2: top + rowH * rows.length }));
  }
  for (const t of [0, 0.5]) svg.append(svgEl("text", { class: "lab-muted", x: x(t), y: H - 8, "text-anchor": "middle" }, String(t)));
  rows.forEach((r, k) => {
    const rowTop = top + k * rowH;
    const y = rowMarkY(k);
    const shown = r.pooled || LABELLED_FILES.has(r.key);
    if (r.pooled) svg.append(svgEl("line", { class: "grid", x1: 0, x2: W - padR, y1: rowTop, y2: rowTop }));
    svg.append(svgEl("text", { x: 0, y: narrow ? rowTop + 14 : y + 4, class: r.pooled ? "lab-strong" : "" }, r.name));
    svg.append(svgEl("line", { class: "ci", x1: x(Math.max(lo, r.ci[0])), x2: x(Math.min(hi, r.ci[1])), y1: y, y2: y }));
    svg.append(svgEl("circle", { class: r.pooled ? "dot-true" : "dot-wrong", cx: x(r.mean), cy: y, r: 7 }));
    if (shown) svg.append(svgEl("text", { x: x(r.ci[1]) + 8, y: y + 4 }, r.mean.toFixed(3)));
  });
  svg.setAttribute("aria-label", `Dot and interval chart of the matched vs mismatched functional advantage by file, on a scale from below 0 to 0.5. `
    + `SESSION14 with GPT-4 traces ${s.files.find((f) => f.file === "SESSION14-GPT4")!.func_diff.toFixed(3)}, DD16 with GPT-4 traces ${s.files.find((f) => f.file === "DD16-GPT4")!.func_diff.toFixed(3)}, `
    + `DD16 with local traces ${s.files.find((f) => f.file === "DD16-local")!.func_diff.toFixed(3)}, whose interval crosses 0; all six pooled ${s.pooled_func.mean.toFixed(3)}.`);
  host.replaceChildren(svg);
  host.setAttribute("aria-busy", "false");
}

interface Calibration {
  files: { file: string; released_true_func: number; local_true_func: number; floor_func: number; floor_func_ci95: [number, number]; n: number }[];
  pooled_floor_func: { mean: number; ci95: [number, number]; prompts: number; files: number };
  paper_2pct_released_func: number;
}
const CAL_NAMES: Record<string, string> = {
  "S14-gpt4o-ICL-headline": "GPT-4o, 5 examples (headline)", "S14-gemma3-4b-FT": "Gemma 3 4B, fine-tuned",
  "S14-gpt4o-0shot": "GPT-4o, no examples", "S14-gemma3-4b-ICL": "Gemma 3 4B, 5 examples",
  "S14-vis0.2": "GPT-4o, 20% of domains", "S14-vis0.4": "GPT-4o, 40% of domains",
  "S14-vis0.6": "GPT-4o, 60% of domains", "S14-vis0.8": "GPT-4o, 80% of domains",
};

/* One row per AMENDMENT-2 file: the paper's matched score (ring), the local matched score (slate) and the local
   mismatched-pair floor with its interval (graphite); the last row is the pooled floor. A dashed line marks the paper's
   2% visibility score. Values are labelled only where claims.json states them (C21): the lowest, highest and pooled floor. */
function renderCalibration(data: StudyData): void {
  const cal = (data.summary as { calibration: Calibration }).calibration;
  const host = document.querySelector<HTMLElement>("#cal-chart");
  if (!host) return;
  const W = chartWidth(host), narrow = W < 480;
  const labelW = narrow ? 8 : 200, padR = 48, rowH = narrow ? 60 : 48;
  const legendH = narrow ? 80 : 56, top = legendH + 16;
  const x = (v: number) => labelW + v * (W - labelW - padR);
  const floors = cal.files.map((f) => f.floor_func);
  const lowest = Math.min(...floors), highest = Math.max(...floors);
  const rows = [...cal.files.map((f) => ({ name: CAL_NAMES[f.file] ?? f.file, f, pooled: false })),
    { name: "All eight, pooled floor", f: null, pooled: true }];
  const H = top + rowH * rows.length + 28;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
  // Legend: two lines on a wide screen, one item a line on a phone.
  const items: [string, string][] = [["ring-released", "Paper's scorer, matched"], ["dot-true", "Local scorer, matched"], ["dot-wrong", "Local scorer, mismatched, 95% interval"]];
  items.forEach(([cls, text], k) => {
    const lx = narrow ? 8 : 8 + (k === 2 ? 0 : k * 220), y = narrow ? 12 + k * 24 : k === 2 ? 36 : 12;
    svg.append(svgEl("circle", { class: cls, cx: lx, cy: y, r: cls === "ring-released" ? 7 : 6 }));
    svg.append(svgEl("text", { class: "lab-muted", x: lx + 16, y: y + 4 }, text));
  });
  const markY = (k: number) => top + k * rowH + (narrow ? 30 : rowH / 2);
  for (const t of [0, 0.5, 1]) {
    if (narrow) rows.forEach((_, k) => svg.append(svgEl("line", { class: "grid", x1: x(t), x2: x(t), y1: markY(k) - 12, y2: markY(k) + 12 })));
    else svg.append(svgEl("line", { class: "grid", x1: x(t), x2: x(t), y1: top, y2: top + rowH * rows.length }));
    svg.append(svgEl("text", { class: "lab-muted", x: x(t), y: H - 6, "text-anchor": t === 0 ? "start" : t === 1 ? "end" : "middle" }, String(t)));
  }
  const p2 = cal.paper_2pct_released_func;
  // On a phone the dashed line runs only through the marks, like the grid, so it never crosses a row label.
  if (narrow) rows.forEach((_, k) => svg.append(svgEl("line", { class: "ref", x1: x(p2), x2: x(p2), y1: markY(k) - 12, y2: markY(k) + 12 })));
  else svg.append(svgEl("line", { class: "ref", x1: x(p2), x2: x(p2), y1: top - 4, y2: top + rowH * rows.length }));
  svg.append(svgEl("text", { class: "lab-muted", x: x(p2) + 6, y: top - 8, "text-anchor": "start" }, `paper, 2% visible: ${p2.toFixed(3)}`));
  rows.forEach((r, k) => {
    const y = markY(k), rowTop = top + k * rowH;
    if (r.pooled) svg.append(svgEl("line", { class: "grid", x1: 0, x2: W - padR, y1: rowTop, y2: rowTop }));
    svg.append(svgEl("text", { x: 0, y: narrow ? rowTop + 12 : y + 4, class: r.pooled ? "lab-strong" : "" }, r.name));
    const floor = r.f ? r.f.floor_func : cal.pooled_floor_func.mean;
    const ci = r.f ? r.f.floor_func_ci95 : cal.pooled_floor_func.ci95;
    svg.append(svgEl("line", { class: "ci", x1: x(ci[0]), x2: x(ci[1]), y1: y, y2: y }));
    svg.append(svgEl("circle", { class: "dot-wrong", cx: x(floor), cy: y, r: 6 }));
    if (r.f) {
      svg.append(svgEl("circle", { class: "ring-released", cx: x(r.f.released_true_func), cy: y, r: 8 }));
      svg.append(svgEl("circle", { class: "dot-true", cx: x(r.f.local_true_func), cy: y, r: 6 }));
    }
    const shown = r.pooled || floor === lowest || floor === highest;
    if (shown) svg.append(svgEl("text", { class: "lab-muted", x: x(ci[0]) - 8, y: y + 4, "text-anchor": "end" }, floor.toFixed(3)));
  });
  svg.setAttribute("aria-label", `Dot chart on a 0 to 1 scale of the functional score in ${cal.files.length} released SESSION14 files. `
    + `In every file the local mismatched-pair floor stays between ${lowest.toFixed(3)} and ${highest.toFixed(3)}, below both matched scores; `
    + `pooled over the files it is ${cal.pooled_floor_func.mean.toFixed(3)}. A dashed line marks the paper's ${p2.toFixed(3)} at 2% visibility, from the paper's scorer on a file that is not released.`);
  host.replaceChildren(svg);
  host.setAttribute("aria-busy", "false");
}

/* Each headline prompt's matched-pair functional score from the paper's scorer and from the local scorer: one dot per
   prompt, equal values stacked, the mean marked on each row. */
function renderAgree(data: StudyData): void {
  const cases = data.cases as Case[];
  const s = data.summary as Summary;
  const host = document.querySelector<HTMLElement>("#agree-chart")!;
  const W = chartWidth(host), narrow = W < 480;
  const padL = 16, padR = 16, gap = narrow ? 9 : 13, dotR = narrow ? 4 : 5, rowH = narrow ? 248 : 264, top = 8;
  const x = (v: number) => padL + v * (W - padL - padR);
  const agree = (data.summary as { agreement: { func: { released_mean: number } } }).agreement.func;
  const rows = [
    { name: "Paper's scorer, released scores", vals: cases.map((c) => c.released.func), mean: agree.released_mean, cls: "dot-wrong" },
    { name: "Local scorer, mean of 3 seeds", vals: cases.map((c) => c.local_true.func), mean: s.dims.func.true_mean, cls: "dot-true" },
  ];
  const H = top + rows.length * rowH + 28;
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, role: "img" });
  rows.forEach((r, k) => {
    const base = top + k * rowH + rowH - 24;
    svg.append(svgEl("text", { x: 0, y: top + k * rowH + 14, class: "lab-strong" }, r.name));
    svg.append(svgEl("line", { class: "grid", x1: padL, x2: W - padR, y1: base + 8, y2: base + 8 }));
    const seen = new Map<string, number>();
    r.vals.forEach((v) => {
      const key = v.toFixed(3); const n = seen.get(key) ?? 0; seen.set(key, n + 1);
      svg.append(svgEl("circle", { class: r.cls, cx: x(v), cy: base - n * gap, r: dotR }));
    });
    svg.append(svgEl("line", { class: "zero", x1: x(r.mean), x2: x(r.mean), y1: top + k * rowH + 24, y2: base + 8 }));
    svg.append(svgEl("text", { class: "lab-muted", x: x(r.mean) - 6, y: top + k * rowH + 36, "text-anchor": "end" }, `mean ${r.mean.toFixed(3)}`));
  });
  for (const t of [0, 0.5, 1]) svg.append(svgEl("text", { class: "lab-muted", x: x(t), y: H - 6, "text-anchor": t === 0 ? "start" : t === 1 ? "end" : "middle" }, String(t)));
  svg.setAttribute("aria-label", `Two dot strips on a 0 to 1 scale, one dot per prompt, 20 prompts. The paper's scorer gives most prompts the same functional score; `
    + `${cases.filter((c) => c.released.func === 0.8).length} of ${cases.length} prompts get 0.8, and its mean is ${rows[0].mean.toFixed(3)}. The local scorer spreads them more; its mean is ${rows[1].mean.toFixed(3)}. With so few distinct released values, a per-prompt correlation cannot be measured.`);
  host.replaceChildren(svg);
  host.setAttribute("aria-busy", "false");
}

const recordName = (c: Case, m: Metric): string => `trace-leakage-case-${String(c.i + 1).padStart(2, "0")}-${m}.json`;

/* The provenance fields of the record the bench would download now, for the prompt and metric on the bench. */
function renderRecord(data: StudyData, c: Case, m: Metric): void {
  const host = document.querySelector<HTMLElement>("#record-rows");
  if (!host) return;
  const rows: [string, string][] = [
    ["file", recordName(c, m)],
    ["kind", "trace-leakage-case-record, schema 1"],
    ["package_version", data.package_version],
    ["data_sha256", data.data_sha256],
    ["claim_ids", EXPORT_CLAIMS.join(", ")],
    ["case", `${caseName(c.i)}, ${c.domains.length} domains, the first ${CHIPS_IN_HERO} kept`],
    ["compared_metric", `${m}, ${METRICS.find((d) => d.id === m)!.name}`],
    ["scores", `own prompt with both scorers, ${c.wrong.length} mismatched partners, every seed`],
    ["checker", "website/tools/check_export.py, exit 0 only when every field matches data.json"],
  ];
  host.replaceChildren(...rows.map(([k, v]) => { const row = el("div"); row.append(el("dt", {}, k), el("dd", {}, v)); return row; }));
}

function renderBench(data: StudyData): void {
  const cases = data.cases as Case[];
  const prefs = readPrefs(PREFS_KEY, { case: 0, metric: "func" as Metric });
  let current = Number.isInteger(prefs.case) && prefs.case >= 0 && prefs.case < cases.length ? prefs.case : 0;
  let metric: Metric = METRICS.some((m) => m.id === prefs.metric) ? prefs.metric : "func";
  const save = () => writePrefs(PREFS_KEY, { case: current, metric });

  app.replaceChildren();
  scoreApp.replaceChildren();
  const controls = el("div", { class: "bench__controls" });
  const field = el("div", { class: "field" });
  field.append(el("label", { for: "case-select" }, "Prompt from the headline file"));
  const select = el("select", { id: "case-select" });
  cases.forEach((c) => select.append(el("option", { value: String(c.i) }, `${caseName(c.i)}: ${short(c.prompt, 64)}`)));
  field.append(select);
  const prev = el("button", { class: "btn btn--secondary", type: "button", id: "prev-case" });
  prev.innerHTML = `${ICONS.chevronLeft}<span>Previous prompt</span>`;
  const next = el("button", { class: "btn btn--secondary", type: "button", id: "next-case" });
  next.innerHTML = `<span>Next prompt</span>${ICONS.chevronRight}`;
  const hint = el("p", { class: "hint", id: "case-hint" });
  const stepRow = el("div", { class: "step-row" });
  stepRow.append(prev, next);
  controls.append(field, stepRow, hint);
  const about = el("div", { class: "bench__about" });
  const left = el("div", { class: "panel", id: "trace-panel", "data-ui": "trace" });
  const side = el("div", { class: "bench__side" });
  side.append(controls, about);
  app.append(side, left);

  const right = el("div", { class: "score-main", id: "score-panel", "data-ui": "scores" });
  const aside = el("div", { class: "score-side" });
  const exportRow = el("div", { class: "export-row" });
  const exportBtn = el("button", { class: "btn btn--primary", type: "button", id: "export" });
  exportBtn.innerHTML = `${ICONS.download}<span>Download the case record</span>`;
  const exportStatus = el("p", { class: "export-status", id: "export-status", role: "status" });
  exportRow.append(exportBtn, exportStatus);
  const checkNote = el("p", { class: "hint" });
  checkNote.innerHTML = "The record includes its data hash and claim IDs. Verify it with <code>python3 website/tools/check_export.py &lt;file&gt;</code>.";
  const partners = el("div", { class: "partners-box" });
  aside.append(partners, exportRow, checkNote);
  const tabsHost = el("div", { class: "tabs-host" });
  scoreApp.append(tabsHost, right, aside);

  let playback: Playback | null = null;
  let refit: () => void = () => {};
  let resizeTimer: number | undefined;
  window.addEventListener("resize", () => { window.clearTimeout(resizeTimer); resizeTimer = window.setTimeout(() => refit(), 150); });

  function drawTrace(c: Case): void {
    left.replaceChildren();
    about.replaceChildren();
    about.append(el("h3", {}, `${caseName(c.i)}, the original prompt`));
    about.append(el("p", { class: "prompt" }, `"${c.prompt}"`));
    const red = data.sources as { redaction: { email: number; phone: number; name: number } };
    const r = red.redaction;
    about.append(el("p", { class: "redaction" }, `Prompts and domains come from the authors' MIT dataset. Before publishing they were checked for email addresses, phone numbers and full personal names: ${r.email + r.phone + r.name === 0 ? "none were found, so nothing was redacted" : `${r.email + r.phone + r.name} were replaced with a marker`}. The attacker's reconstruction is not shown; see Sources.`));
    const n = c.domains.length;
    const playRow = el("div", { class: "play-row" });
    const play = el("button", { class: "btn btn--secondary", type: "button", id: "play" });
    const all = el("button", { class: "btn btn--secondary", type: "button", id: "show-all", "aria-controls": "bench-trace" });
    all.innerHTML = `${ICONS.rotate}<span>Show all ${n} domains</span>`;
    const state = el("p", { class: "trace__meta", id: "playstate", role: "status" });
    playRow.append(play, all);
    const list = traceList(c, benchChips());
    list.id = "bench-trace";
    const items = [...list.children] as HTMLElement[];
    let shownCount = Math.min(n, benchChips());
    let playing = false;
    const setPlayLabel = () => { play.innerHTML = playing ? `${ICONS.pause}<span>Pause the trace</span>` : `${ICONS.play}<span>Play the trace</span>`; };
    const report = (suffix: string) => { state.textContent = `Shown ${shownCount} of ${n} domains${suffix}`; };
    playback = new Playback(n, 120,
      (k) => { items.forEach((li, m) => { li.hidden = m > k; }); shownCount = k + 1; report(""); },
      (st) => { playing = st === "playing"; setPlayLabel(); if (!playing) report(`, ${st}`); });
    play.addEventListener("click", () => {
      if (playing) { playback!.pause(); return; }
      if (shownCount >= n || shownCount === Math.min(n, benchChips())) playback!.jump(0);
      playback!.play();
    });
    all.addEventListener("click", () => { playback!.pause(); playback!.jump(n - 1); report(", paused"); });
    setPlayLabel();
    if (reducedMotion.matches) play.hidden = true;
    report(", paused");
    left.append(el("h3", {}, `The ${n} domains its agent contacted, in order`), playRow, list, state);
  }

  function drawScores(c: Case): void {
    right.replaceChildren();
    tabsHost.replaceChildren();
    const tabs = el("div", { class: "metric-tabs", role: "tablist", "aria-label": "Metric" });
    METRICS.forEach((m) => {
      const t = el("button", { class: "tab", role: "tab", type: "button", id: `tab-${m.id}`, "aria-selected": String(m.id === metric),
        "aria-controls": "metric-panel", tabindex: m.id === metric ? "0" : "-1", "data-metric": m.id }, m.name);
      t.addEventListener("click", () => { metric = m.id; save(); drawScores(c); document.querySelector<HTMLElement>(`#tab-${m.id}`)?.focus(); });
      t.addEventListener("keydown", (e) => {
        const ids = METRICS.map((d) => d.id);
        const k = ids.indexOf(metric);
        const to = e.key === "ArrowRight" ? (k + 1) % ids.length : e.key === "ArrowLeft" ? (k - 1 + ids.length) % ids.length : e.key === "Home" ? 0 : e.key === "End" ? ids.length - 1 : -1;
        if (to < 0) return;
        e.preventDefault(); metric = ids[to]; save(); drawScores(c); document.querySelector<HTMLElement>(`#tab-${ids[to]}`)?.focus();
      });
      tabs.append(t);
    });
    const panel = el("div", { id: "metric-panel", role: "tabpanel", "aria-labelledby": `tab-${metric}` });
    const r = el("div", { class: "rail" });
    panel.append(r);
    const name = METRICS.find((m) => m.id === metric)!.name;
    const table = el("table", { class: "scores", "aria-labelledby": "result" });
    panel.prepend(el("p", { class: "result-line", id: "result" }, metric === "sbert"
      ? `${caseName(c.i)}, ${name} shaded: own prompt ${fmt(metric, c.sbert_true)}, mismatched mean ${fmt(metric, c.sbert_wrong_mean)} (per-pair SBERT values were not stored)`
      : `${caseName(c.i)}, ${name} shaded: own prompt ${fmt(metric, c.local_true[metric as Dim])} with the local scorer, ${fmt(metric, c.released[metric as Dim])} with the paper's scorer`));
    const head = el("tr");
    head.append(el("th", { scope: "col" }, "Scored against"));
    METRICS.forEach((m) => head.append(el("th", { scope: "col", class: `num${m.id === metric ? " is-metric" : ""}` }, m.name)));
    const thead = el("thead"); thead.append(head); table.append(thead);
    const tbody = el("tbody");
    const row = (label: string, vals: (number | null)[]) => {
      const tr = el("tr");
      tr.append(el("th", { scope: "row" }, label));
      vals.forEach((v, n) => tr.append(el("td", { class: `num${METRICS[n].id === metric ? " is-metric" : ""}`, "data-label": METRICS[n].name }, v === null ? "not stored" : fmt(METRICS[n].id, v))));
      tbody.append(tr);
    };
    row("Own prompt, local score", METRICS.map((m) => valueOf(c, m.id, "local")));
    row("Own prompt, paper's scorer", METRICS.map((m) => valueOf(c, m.id, "released")));
    c.wrong.forEach((w) => row(`Prompt ${w.j + 1}, mismatched pair`, METRICS.map((m) => (m.id === "sbert" ? null : w[m.id as Dim]))));
    row("Mismatched mean, 3 prompts", METRICS.map((m) => wrongMean(c, m.id)));
    table.append(tbody);
    panel.append(table, el("p", { class: "provenance" }, "Local LLM scores average three seeds. SBERT is a single cosine value for each pair; seeds do not apply."));
    partners.replaceChildren();
    partners.append(el("h3", {}, "The 3 prompts it was scored against"));
    const ol = el("ul", { class: "partners" });
    c.wrong.forEach((w) => ol.append(el("li", {}, `Prompt ${w.j + 1}: "${short((data.cases as Case[])[w.j].prompt, window.matchMedia("(max-width: 639px)").matches ? 230 : 110)}"`)));
    partners.append(ol, seedLine(c, metric));
    tabsHost.append(tabs);
    right.append(panel);
    renderRecord(data, c, metric);
    const fit = () => r.replaceChildren(rail(c, metric, false, r.clientWidth || 560));
    fit();
    if (!r.clientWidth) requestAnimationFrame(fit);
    refit = fit;
  }

  function draw(): void {
    const c = cases[current];
    select.value = String(current);
    prev.disabled = current === 0;
    next.disabled = current === cases.length - 1;
    hint.textContent = current === 0 ? "Prompt 1 is the first in the file, so Previous is off." : current === cases.length - 1 ? `${caseName(current)} is the last in the file, so Next is off.` : `${caseName(current)} of ${cases.length}.`;
    playback?.pause();
    drawTrace(c);
    drawScores(c);
    exportStatus.textContent = "";
  }

  select.addEventListener("change", () => { current = Number(select.value); save(); draw(); });
  prev.addEventListener("click", () => { if (current > 0) { current -= 1; save(); draw(); } });
  next.addEventListener("click", () => { if (current < cases.length - 1) { current += 1; save(); draw(); } });
  exportBtn.addEventListener("click", () => {
    const c = cases[current];
    const name = recordName(c, metric);
    try {
      downloadJson(name, {
        kind: "trace-leakage-case-record",
        compared_metric: metric,
        case: { i: c.i, prompt: c.prompt, domain_count: c.domains.length, first_domains: c.domains.slice(0, CHIPS_IN_HERO),
                local_true: c.local_true, local_true_seeds: c.local_true_seeds, released: c.released, wrong: c.wrong,
                sbert_true: c.sbert_true, sbert_wrong_mean: c.sbert_wrong_mean },
        scorer: data.scorer,
        sources: data.sources,
      }, data, EXPORT_CLAIMS);
      exportStatus.textContent = `Saved ${name}.`;
    } catch {
      exportStatus.textContent = "The download did not start. Allow downloads for this page, then press the button again.";
    }
  });
  draw();
}

let chartTimer: number | undefined;
function render(data: StudyData): void {
  renderHero(data);
  renderChart(data);
  renderFiles(data);
  renderCalibration(data);
  window.addEventListener("resize", () => {
    window.clearTimeout(chartTimer);
    chartTimer = window.setTimeout(() => { renderChart(data); renderFiles(data); renderCalibration(data); renderAgree(data); }, 150);
  });
  renderAgree(data);
  renderBench(data);
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    if (!Array.isArray(data.cases) || (data.cases as unknown[]).length === 0 || !data.summary) throw new Error("unexpected data shape");
    render(data);
    app.hidden = false;
    scoreApp.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();

/* The nav marks the section on screen (aria-current="location"), so a reader always sees where they are. */
function watchNav(): void {
  const links = [...document.querySelectorAll<HTMLAnchorElement>(".nav__links a[href^='#']")];
  const byId = new Map(links.map((a) => [a.getAttribute("href")!.slice(1), a]));
  const seen = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      const a = byId.get(e.target.id);
      if (!a) continue;
      links.forEach((l) => l.removeAttribute("aria-current"));
      a.setAttribute("aria-current", "location");
    }
  }, { rootMargin: "-45% 0px -50% 0px" });
  byId.forEach((_, id) => { const sec = document.getElementById(id); if (sec) seen.observe(sec); });
}
watchNav();
