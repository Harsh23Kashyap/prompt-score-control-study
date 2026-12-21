# Third-party notices

## Code shipped with the website

- website/public/assets/motion/motion.js, website/public/assets/motion/motion.css, website/public/assets/moments/moments.js, website/public/assets/moments/lib.js, website/public/assets/moments/counter-rolls/moment.js and website/public/assets/moments/counter-rolls/moment.css: copied unchanged from tasteskill 2.5.1 (github.com/Leonxlnx/taste-skill, skills/taste-skill/assets), MIT License, Copyright (c) 2026 Leonxlnx. They run the hero entrance, the hover layer and the counter moment on the reproduction row.
- Icons in website/src/icons.ts: Lucide (lucide-static 1.68.0), ISC License, Copyright (c) Lucide Contributors.
- Fonts: Archivo (Omnibus-Type) and Source Serif 4 (Frank Grießhammer, Adobe), SIL Open Font License 1.1, self-hosted from the npm packages @fontsource-variable/archivo 5.3.1 and @fontsource-variable/source-serif-4 5.3.2. Licence checked with the /ui fonts tool against google/fonts METADATA (ofl/archivo, ofl/sourceserif4) on 9 Dec 2026.
- Build tools (not shipped): Vite and TypeScript, MIT and Apache 2.0.

## Data shown on the website

- Prompts and domain lists: Hugging Face dataset juniworld/prompt_inference_traces, revision dd1e0a53fa1bf85edc28efe505d3ae8301beaa56, config SESSION14_gpt4, test split (20 rows), MIT License per the dataset card. A copy of the 20 rows sits in website/build/cases-source.json with the parquet sha256 72692170081e57a50f5134ee180aafd03ed839bceb98450d730f37cb6095e520. Checked for email addresses, phone numbers and full personal names; none found.
- Released per-prompt scores (numbers only) from github.com/umass-aisec/wra at commit bb4fccf43243e363264ebbce5413bbde1d547cc6. The repository has no licence file, so its code and its reconstruction texts are not copied into any public file.

## Design method

- The unslop passes and the slop-check tells adapt unslop by Damir Sokolovsky (github.com/heydamir/unslop), CC BY 4.0 (creativecommons.org/licenses/by/4.0). No unslop text or code ships with the site; website/UNSLOP_REVIEW.md records how it was applied.

## Python code, models and data used but not shipped

The Python packages in `environment/uv.lock`, the SBERT model, the local scorer and the authors' unlicensed repository are used on the machine that runs the study and are not copied into this repository. Their licences are listed in DATA_AND_LICENSES.md.
