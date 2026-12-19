**English** | [한국어](README.ko.md)

# ux-baseline

A repository that collects UI/UX rules applicable to any web project and turns them into a single system in which the rules do not conflict.
The end products are not documents to read but **design tokens · component specs · automated checks (lint) · a package for AI agents**.

## Demo

https://github.com/user-attachments/assets/4b170626-1707-4d90-8265-27c016b337dc

Making a theme with the theme picker: choosing the primary color, the accent color and the saturation, then getting the theme JSON (47 s). Tool: [tools/theme-picker/](tools/theme-picker/index.html).

> **Status: 0.x preview.** 486 confirmed rules (68 MUST), 71 conflict decisions, 60 component specs, 159 of 214 automated checks configured.
>
> Limitations — know these before you use it
> - **Rule texts are currently in Korean; translation is in progress.** The rules (`rules/`), conflict decisions (`conflicts/`) and component specs (`components/`) are written in Korean because they are based on Korean public standards (KRDS, KWCAG 2.2) as well as WCAG 2.2. Human-facing docs (this README and `docs/`) are in English with Korean versions alongside (`*.ko.md`).
> - **Not yet reviewed by human experts.** Comparison against the original sources (WCAG 2.2, KWCAG 2.2, the KRDS guideline PDF of 2025.08, the AI transparency guideline) and review of the decisions were all done by AI agents. The review process and the errors found and fixed are in [trials/README.md](trials/README.md).
> - **Automated checks do not cover every rule.** Rules such as "is the wording easy to understand" are checked by people. Which rules are checked: `lint/rule-map.yaml` (`configured: true`).
> - **Some KRDS components** (toast, snackbar, bottom sheet, range slider, quantity stepper, floating button, text-to-speech, back button) are not in the guideline PDF and only appear on the KRDS website, so rules based on them rest on the website alone.
> - **Trials are narrow.** AI application trials covered 7 screen types and 2 Claude models (Opus, Sonnet).
> - This system is not an official interpretation of KRDS or WCAG. Legal compliance is judged against the original texts and by expert review.
> - License: code (checkers, commands, scripts) is MIT; rules, decisions, specs and docs are CC BY 4.0 — [LICENSE](LICENSE). Third-party material (KRDS source tokens, WCAG excerpts, the Pretendard font) follows its own terms.
> - As a preview, responses to issues and questions may be slow. Contact: dev@sizlon.io (bugs and proposals: [GitHub issues](https://github.com/sizlon/ux-baseline/issues)).
> - Terms of use and attribution for source material: [NOTICE.md](NOTICE.md) (KRDS: KOGL Type 1, WCAG: W3C Document License, Pretendard: SIL OFL 1.1). This is an independent project, not affiliated with the Ministry of the Interior and Safety, W3C or others.

## Adopting it in another project

Install from a tag or a release `.tgz` of the GitHub repository `sizlon/ux-baseline` (not yet published to the npm registry). The installed package name is `ux-baseline`.

```sh
npm i -D github:sizlon/ux-baseline#v0.3.0     # or a release .tgz: npm i -D ./ux-baseline-0.3.0.tgz
npx playwright-core install chromium          # for browser checks (once)
npx ux-baseline init                          # config, tokens, AI instructions (AGENTS.md), Claude skill
npx ux-baseline check                         # every check → violations reported with rule IDs (exit code 1 on errors)
```

### Having an AI build web pages
1. Do the installation above once. Coding AIs (Claude Code, Codex, Cursor, …) read the `AGENTS.md`, `CLAUDE.md` and skill created by `init` when they start working — you do not have to explain the rules each time.
2. In the same folder, ask as usual. Describe the screen's purpose and users, whether it is a public service, and the states to build (empty result, error, loading), and ask to be shown the last line of the check result.
   > Build the notice list page of a district office website, with search, a table and pagination, including the no-results and error screens. When done, show the last line of `npx ux-baseline check` as is.
3. Do not trust the AI's "I followed the rules"; run `npx ux-baseline check` yourself and read the top line (`errors N / warnings M`). If there are errors, paste the whole report to the AI and have it fix them.

Automated checks do not see every rule (whether wording is easy to understand, for example, is checked by people). In a chat window that cannot run the check command, the check → fix loop is skipped, so a coding AI working in the project folder is recommended.

Details: [docs/adoption.md](docs/adoption.md). Changes: [CHANGELOG.md](CHANGELOG.md).

### Making a theme
Brand colors, radii and fonts are changed with a single theme file.
- Give one primary color and an 11-step palette is generated. Three candidates: muted · default · vivid.
- Dark mode is derived from the light values automatically.
- At build time a contrast gate fixes or blocks anything below the WCAG thresholds.
- Fonts and line breaking come from language packs (`<html lang>`: ko · en · ja); right-to-left languages flip with `<html dir="rtl">`.

```json
{ "name": "acme", "extends": "zinc", "overrides": {},
  "brand": { "colors": { "primary": "#4f46e5" }, "anchor": { "primary": "500" } } }
```

Guide: [docs/theming.md](docs/theming.md). The scale generation algorithm (exact numbers and test vectors for other implementations): [docs/palette-generator.md](docs/palette-generator.md).
To compare the candidates visually, open the theme picker [tools/theme-picker/index.html](tools/theme-picker/index.html) in a browser (a single HTML file, no install). It runs the same generator as the build (checked against the test vectors), previews the palette on a sample landing page and admin screen, and copies or downloads the theme file.

## Stages

1. **Collect** — gather rule candidates. Always record the source.
2. **Normalize** — rewrite every rule in the same format and merge duplicates.
3. **Resolve conflicts** — decide conflicts between rules by the priority principle and record why.
4. **Platform** — turn confirmed rules into tokens / component specs / checks / an AI package.

The `stage` field of each rule file shows how far that rule has come.

## Layout

```
schema/        JSON schemas for rules, conflict records and the source registry; category list; rule template
rules/<CAT>/   one rule = one YAML file (e.g. rules/A11Y/A11Y-001.yaml)
sources/       source registry (registry.yaml) — rules reference sources by ID
conflicts/     conflict resolution records (CF-###.yaml)
tokens/        design tokens (W3C DTCG JSON → tokens/build/tokens.css), fonts (fonts.css · fonts/), design-system source (design-system.yaml) — stage 4
themes/        brand themes (default zinc) — docs/theming.md
locales/       language packs (ko · en · ja: fonts and line breaking)
components/    component specs: standard markup · CSS · states · keyboard · applicable rules (YAML, validated) — stage 4
lint/          stylelint (with custom rules) · html-validate · axe-core config, rule↔check map rule-map.yaml — stage 4
dist/          outputs for AI: core summary (for AGENTS.md/CLAUDE.md), per-category details, component specs, Claude skill package — stage 4
kit/           commands of the installable package (ux-baseline init · check · update) and the check engine, adoption test (kit/test/e2e.mjs)
tools/         theme picker (tools/theme-picker/index.html) — pick a primary color and download a theme file
trials/        AI application trials — work from agents given only the package, graded by the same check engine
docs/          normalization policy, copy of the project charter (charter.md), adoption guide (adoption.md)
scripts/       validator and other tools
tests/         validator tests
```

## Categories

LAYOUT layout · TYPO typography · COLOR color & contrast · SPACE spacing · SHAPE shape · NAV navigation ·
FORM forms & input · STATE feedback & state · A11Y accessibility · RESP responsive · MOTION motion ·
COPY copy & microcopy · PERF perceived performance · AI AI features

`schema/categories.yaml` is the source of the list; the validator rejects categories not in it.

## Rule format

Copy `schema/rule.template.yaml`. Fields map to the project format as follows.

| Project format | Field |
|---|---|
| ID | `id` (+ `category`) |
| Strength | `strength`: MUST / SHOULD / MAY |
| Rule | `statement` |
| Measurement | `measurement` — `type: guide` if it cannot be judged |
| Automated check | `automation` |
| Rationale | `rationale` |
| Sources | `sources[].ref` → `sources/registry.yaml` |
| Scope | `scope` |
| Exceptions | `exceptions` |
| Relations | `relations` (conflicts / depends / duplicates / refines) |
| Examples | `examples.good` / `examples.bad` (required for confirmed rules) |
| Status | `status.value`: candidate / confirmed / deprecated |

Extra fields: `stage` (progress stage), `needs_verification`, `korean_specific` (rules specific to Korean-language web).

## Priority when rules conflict

1. Law and accessibility (WCAG 2.2, KWCAG 2.2)
2. The user's task completion (usability)
3. Consistency (fit with the system's own rules)
4. Aesthetic preference

## Source reliability

Distinguished by `type` in `sources/registry.yaml`.
Standards (`standard`) and verified research (`research`) come first; design systems are reference cases (`reference_system`),
and conventions without evidence are marked as preference (`preference`). A source stays `verified: false` until the original has been opened and checked.

## Validation

```sh
pip install -r requirements.txt
python scripts/validate.py                    # format, stage, status, references, vague wording
python scripts/validate.py --base origin/main # + rule/conflict ID removal or change
python -m unittest discover -s tests          # validator tests
python scripts/build_tokens.py --check        # token outputs up to date
python scripts/build_dist.py --check          # dist/ up to date
cd lint && npm ci && npm test && npm run rulemap:check   # checker fixtures, component specs, rule-map
```

Main rules the validator enforces:

- file name = ID, directory = category, only listed categories
- from stage 2 every field is required; `type: rule` requires a measurement
- rules that cannot be judged (`guide`) cannot be MUST
- from stage 3 every conflict relation needs a resolution record (`CF-###`), reflected in the record and in the rules on both sides
- confirmed rules need good and bad examples, verified sources and `needs_verification: false`
- vague wording in statements and measurements ("적절히" (appropriately), "충분히" (sufficiently), …): error for confirmed rules, warning for candidates from stage 2
- a rule or conflict ID that once existed must not disappear (deprecate via `status`)
- `platformed` only for confirmed rules whose stylelint · html-validate · axe-core checks in rule-map are all configured
- component specs: applicable rules must be confirmed rules, CSS variables must exist in the tokens, required part classes must appear in the markup.
  The markup and CSS themselves are checked by `lint/test-components.mjs` with stylelint · html-validate · axe-core for zero violations
- `tokens/design-system.yaml` (design-system token descriptions) must describe every built token

GitHub Actions runs the same checks on every push and PR.
