**English** | [한국어](adoption.ko.md)

# Adoption guide — `ux-baseline`

How to apply ux-baseline's confirmed rules to another web project. It assumes that people and AI coding agents look at the same check results and fix them.

## 1. Install

```sh
npm i -D github:ngenieer/ux-baseline#v0.2.1
npx playwright-core install chromium     # for browser checks. To use an existing Chromium, set CHROMIUM_PATH
npx ux-baseline init
```

- Install with the same commands in CI. If network restrictions prevent downloading from GitHub, download the release `.tgz` and install it with `npm i -D ./ux-baseline-<version>.tgz`.
- Pin the version with a tag (`#v0.2.1`). Read [CHANGELOG.md](../CHANGELOG.md) before upgrading.

## Having an AI build web pages

After installing once (step 1), just ask as usual.

1. **The instructions are read automatically.** Coding AIs (Claude Code, Codex, Cursor, …) read the `AGENTS.md` (ux-baseline section), `CLAUDE.md` (`@AGENTS.md`) and `.claude/skills/ux-baseline/` created by `init` when they start. The instructions say: "when you change the UI, run `npx ux-baseline check`, fix until there are 0 errors, then report the result".
2. **What to put in the request**
   - What the screen is and who uses it. If it is a public service, say so (KRDS-based rules apply).
   - Ask for **states** too: empty results, errors, loading, confirmation dialogs — that is where most violations appear. Register the states in `states` of `ux-baseline.config.json` so they are checked as well.
   - Ask to be shown the last line of the `check` output as is.

   Example:
   > Build the notice list page of a district office website. It has search, a table and pagination; also build the no-results and error screens. Register the states in states, and when done show the last line of `npx ux-baseline check` as is.
3. **People verify with the checker.** The AI's "I followed the rules" is not verification. Run `npx ux-baseline check` yourself and read the top line (`errors N / warnings M`). If there are errors, paste the whole report to the AI and have it fix them — the report includes the violated rule's statement and the location of the detailed file, so it can be fixed directly.
4. **Limitations**
   - Automated checks do not see every rule. Rules such as whether wording is easy to understand, or whether something is referred to only by sensory characteristics, are checked by people (in trial 3 such violations remained after the checks passed — trials/README.md).
   - In a chat window that cannot run the check command, the check → fix step is skipped. Use a coding AI that works in the project folder.

## 2. What `init` creates

| File | Kind | Contents |
|---|---|---|
| `ux-baseline.config.json` | edited by the project | `html` · `css` globs to check, `ignore`, dev server `urls`, state reproduction `states`, token location `cssDir`, installed version |
| `stylelint.config.mjs` | edited by the project | `extends: ["ux-baseline/stylelint"]` + `ignoreFiles`. Left untouched if it already exists |
| `.htmlvalidate.json` | edited by the project | plugin `ux-baseline/html-validate` + preset `ux-baseline:recommended`. Left untouched if it already exists |
| `vendor/ux-baseline/tokens.css`, `base.css` | managed file | design tokens (CSS variables) and base styles. Rewritten by `update` |
| `vendor/ux-baseline/color-scheme.js` | managed file | stores the user's color-mode choice (light · dark · system). Rewritten by `update` |
| `vendor/ux-baseline/fonts.css`, `fonts/pretendard/` | managed file | Korean font Pretendard (SIL OFL 1.1, distributed with LICENSE.txt). `update` replaces only `fonts/pretendard/` |
| `ux-baseline` section of `AGENTS.md` | managed section | check → fix loop instructions + MUST rule summary. Content outside the section is left untouched |
| `CLAUDE.md` | one line added | `@AGENTS.md` (so Claude Code reads AGENTS.md) — created if missing, otherwise only the line is added |
| `.claude/skills/ux-baseline/` | managed file | Claude skill: detailed rules per category, 57 component specs |
| `package.json` | script added | `"ux:check": "ux-baseline check"` |

Do not edit managed files and sections by hand. If a rule does not fit the project, propose the change to the rule repository (ngenieer/ux-baseline).

Load (`fonts.css` →) `tokens.css` → `base.css` → project CSS, in that order. Without `fonts.css` the page uses system fonts. The language is set by `<html lang>` and the writing direction by `<html dir>`. To change brand colors and fonts, see [theming.md](theming.md). With a bundler you can import straight from the package, e.g. `@import "ux-baseline/tokens.css";` (then the `cssDir` copy is not needed).

## 3. `check`

```sh
npx ux-baseline check                       # all html · css in the config
npx ux-baseline check src/pages/signup      # only a directory or file
npx ux-baseline check --url http://localhost:5173/   # a dev server page (html-validate also runs on the rendered DOM)
npx ux-baseline check --report ux-report.md --json ux-report.json
```

| Check | Tool | Target |
|---|---|---|
| non-token values, removed focus indicators, unit and font rules | stylelint + custom rules | CSS files |
| alternative text, labels, landmarks, system decisions (date format, required marker, error summary, dialog button wording) | html-validate + custom rules | HTML files and rendered DOM |
| WCAG 2.2 A · AA (including color contrast) | axe-core | pages opened in Chromium |
| horizontal overflow at 320px, Tab focus visibility, dialog focus · Esc · focus trap, arrow keys in tabs, Enter on disclosures, leave-while-editing confirmation (warning) | custom browser checks | pages opened in Chromium |
| sensory-wording candidates (COPY-001, warning), progress indicators flashing for work that finished within 1 second (STATE-002, warning) | custom checks | text in HTML or produced by scripts, while running `states` |

### Checking script-driven states (`states`)
`check` only sees the page as first opened. For states changed by scripts — input errors, loading, results, error screens, open panels — write reproduction steps in `states` of `ux-baseline.config.json`, and axe-core · 320px · focus checks also run in those states (in a full check).

```json
"states": [
  { "page": "index.html", "name": "입력 오류", "steps": [{ "click": "#submit" }, { "waitFor": "#error-summary" }] },
  { "page": "index.html", "name": "서비스 오류", "steps": [{ "check": "#demo-error" }, { "click": "#submit" }, { "waitFor": "#error-box" }] }
]
```
`page` may carry a query or hash (`"index.html?demo=empty"`) — for states that depend on time or data, make the page accept a reproduction mode through the query.
Steps: `click` (selector) · `fill` ([selector, value]) · `check` (selector) · `select` ([selector, value]) · `press` (key) · `waitFor` (until the selector is visible) · `wait` (ms). A step that cannot run is reported as an error (`state-step`).
While reproducing a state, a progress indicator (`[role=progressbar]` · `progress` · `.spinner`, or the `progressSelector` setting) that appears and disappears within 1 second produces a STATE-002 warning.
The AGENTS.md instructions tell AI agents to add to `states` whenever they add a state.

- The report groups violations by rule ID and attaches the rule statement and the location of the detailed file (`.claude/skills/ux-baseline/references/<CAT>.md`). Error = based on a MUST rule, warning = based on SHOULD · MAY.
- Exit code: 1 if there are errors, or if browser checks could not run because Chromium is missing. `--no-browser` runs only the static checks and says so in the report.
- Rules without an automated check (some confirmed rules) are checked by people. Which rules are checked is in the package's `lint/rule-map.yaml` (`configured: true`).

### CI example (GitHub Actions)
```yaml
- run: npm ci
- run: npx playwright-core install --with-deps chromium
- run: npx ux-baseline check --report ux-report.md
```

## 4. `update`

```sh
npm i -D github:ngenieer/ux-baseline#v<new version>
npx ux-baseline update
npx ux-baseline check
```
Replaces tokens, base styles, the AGENTS.md section and the skill with the new version. Project settings in `stylelint.config.mjs`, `.htmlvalidate.json` and `ux-baseline.config.json` stay as they are.

## 5. Adjusting the checks

- If your class names differ from the specs, change them with the custom rule options (e.g. `classNames` of `ux-baseline/sr-only-*`) — see the table in lint/README.md.
- Exclude external UI kit CSS with `ignoreFiles` · `ignore` (CF-049).
- Turning a rule off means breaking the rule. If it is a false positive, report it to the rule repository — false positives found in the trials have been fixed in the checkers (trials/README.md).
