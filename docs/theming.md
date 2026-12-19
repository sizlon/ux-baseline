**English** | [한국어](theming.ko.md)

# Making a theme

A site's appearance is set in three layers.

| Layer | What changes | File |
|---|---|---|
| Brand theme | token values such as colors and radii | `themes/<name>.theme.json` |
| Language pack | fonts, line height, line breaking | `locales/<lang>.pack.json` (+ the theme's `locales`) |
| Shared baseline | accessibility thresholds (contrast, focus, target size) and high contrast | not changed |

A theme changes only token **values and references**. Token names, structure and component CSS stay the same, so component specs and checks are unchanged when the theme changes.

## 1. The smallest theme — one primary color

```json
{
  "$schema": "../schema/theme.schema.json",
  "name": "acme",
  "extends": "zinc",
  "brand": {
    "variant": "default",
    "colors": { "primary": "#4f46e5" },
    "anchor": { "primary": "500" }
  },
  "overrides": {}
}
```

- **`extends`**: the parent theme. It inherits the default theme `zinc` (shadcn/ui-like) and lists only what differs.
- **`brand.colors`**: give one base color per family (primary · secondary · danger · warning · success · information · point) and 11 steps (5…95) are generated.
  - Algorithm and exact numbers: [palette-generator.md](palette-generator.md)
- **`brand.variant`**: one of three candidates from the same base color. Lightness is the same; only chroma differs.
  - `muted`: relative chroma × 0.8
  - `default`
  - `vivid`: × 1.2
  - Preview: `python scripts/palette_gen.py "#4f46e5" --anchor 500 --variant vivid`
- **`brand.anchor`**: the step where the base color is placed. If the button fill (`color-button-primary-fill` = `primary.50`) must equal the base color exactly, use `"500"` (= KRDS 50).
  - `auto` (default) places it on the step with the nearest lightness.

## 2. Setting values directly — `overrides`

Overrides generated or inherited values by token path. Every entry states the reason for its value (`source`).

```json
"overrides": {
  "palette.light.primary.60": { "$value": "#4338ca", "source": "PREFERENCE — 브랜드 가이드 hover 색" },
  "theme.light.color.link.default": { "$value": "{palette.light.primary.60}", "source": "PREFERENCE — 링크를 주조색 계열로" },
  "theme.dark.color.background.white": { "$value": "{palette.light.gray.95}", "source": "PREFERENCE — 다크 바탕" },
  "radius.medium1": { "$value": { "value": 0.5, "unit": "rem" }, "source": "PREFERENCE — 둥근 모서리 8px" }
}
```

| Path | Meaning |
|---|---|
| `palette.light.<family>.<step>` | raw palette color (`#rrggbb`) |
| `theme.light.color.…` | light-mode semantic token. A palette reference `{palette.light.…}` or a color |
| `theme.dark.color.…` | dark semantic token (section 3) |
| `radius.…`, `shadow.…` etc. | mode-independent tokens. Dimensions use the DTCG form `{ "value": 0.5, "unit": "rem" }` |

- **Order**: parent theme → values generated from this theme's `brand` → this theme's `overrides`. Direct values always win.
- **Errors**
  - a token path that does not exist
  - a reference that does not exist
  - a missing `source` (schema)
  - `palette.high-contrast.*` · `theme.high-contrast.*` — high contrast is a shared mode independent of brand and is changed only in `tokens/base.fixes.json`.

## 3. Dark mode

Dark values are derived automatically from the light values (`derive_dark`).

1. The palette step a semantic token points to is flipped within the same family (`100 − step`, nearest step).
   - e.g. `gray.5` → `gray.95`
2. Left unchanged:
   - `*-static` tokens
   - `text-on-*` tokens (text on a fill)
   - the translucent (alpha) family
   - values that do not point to the palette
3. Then the theme's `theme.dark.*` is applied on top. Where flipping alone looks wrong, such as background and text steps, set the value here directly. `zinc`'s `theme.dark.*` is an example.

On the site, follow the system setting or choose with `<html data-color-scheme="dark|light">`. `color-scheme.js` stores the user's choice.

## 4. Contrast gate — the build blocks it

On every build, the text · icon · boundary ↔ background pairs actually used together in component CSS are measured for each mode.

- **Thresholds**
  - text 4.5:1 (high contrast 7:1)
  - icons · control boundaries · chart colors 3:1
- **Automatic correction**: if light or dark falls short, the token moves to the nearest passing step in the same family.
  - Text on a fill moves the fill color.
  - The default → hover → pressed order (COLOR-007) is kept.
- **Correction log**: in the build output and in `--report <file>`.
- **Failure**: if correction cannot make it pass, the build fails. Change the value, or list only justified exceptions with reasons in `tokens/contrast.yaml`.

Detailed rules: [palette-generator.md section 7](palette-generator.md#7-contrast-correction-rules-after-generation-at-build-time)

## 5. Shape — radius and borders

Radius and border width follow the per-component-kind (`kind`) table `tokens/shape-standards.yaml`, and the checkers verify it.

- lint `ux-baseline/token-family`: each property only takes tokens of its own family
- lint `ux-baseline/radius-by-height`: height × 0.125

Changing `radius.*` in a theme changes every component of the same kind together. Do not give individual components different radii.

## 6. Fonts and languages — language packs

- **Default language packs**
  - `ko`: Pretendard (bundled, SIL OFL 1.1), `word-break: keep-all`
  - `en`: Inter
  - `ja`: Noto Sans JP
  - Inter and Noto Sans JP are not bundled. If the site does not load them, system fonts are used.
- **Switching**: follows `<html lang>`. Mixing within a page, such as `<span lang="en">`, also works.
  - The `[lang|="xx"]` blocks in `tokens.css` set the font and line breaking again.
  - Another language inside Korean text does not inherit keep-all.
- **Using Pretendard**: load `fonts.css` before `tokens.css`. It is split into Hangul subsets, so only the files for the characters used are downloaded.
- **keep-all**: lives only in the language pack. Writing it again in component CSS triggers a lint warning (`ux-baseline/keep-all-lang-ko`).
- **Brand fonts** are changed through the theme's `locales`. Changing `font.family.base` through `overrides` is an error.

  ```json
  "locales": {
    "ko": { "font_family": ["Brand Sans KR", "Pretendard", "sans-serif"] },
    "en": { "font_family": ["Brand Sans", "Inter", "sans-serif"], "line_height": 1.6 }
  }
  ```

  - Only `font_family` (ending in a generic family, TYPO-030) and `line_height` (1.5 or more, TYPO-004) can change.
  - KRDS standard-type services (TYPO-010) set `ko.font_family` to `["Pretendard GOV", …]`, and the site loads that font.
- **Right-to-left languages**: `<html dir="rtl">`. Components use only logical properties (LAYOUT-060), so the layout flips by itself.
  - Only direction icons and `translateX` are flipped separately under `:dir(rtl)`.

## 7. Building and using

```sh
python scripts/build_tokens.py --theme themes/acme.theme.json \
  --out-css build/acme/tokens.css --out-json build/acme/tokens.json --report build/acme/contrast.md
```

- The repository's default output (`tokens/build/tokens.css`) is the `zinc` theme. For other themes, give separate output paths.
- On the site, load the built `tokens.css` instead of `vendor/ux-baseline/tokens.css`.
  - `npx ux-baseline update` rewrites only files in the vendor folder, so keep theme outputs outside it.
- After editing a theme, rebuild with the same command. The contrast gate and schema checks run with it.

## 8. Syncing to the design system (claude.ai)

The tokens of the "UX Baseline design system" on claude.ai are generated from this repository.

```sh
python scripts/ds_sync.py --out build/design-system     # tokens.json · tokens.css · fonts/pretendard/
python scripts/ds_sync.py --check                       # check only, generate nothing (validate.py runs the same check)
```

- **The source is `tokens/design-system.yaml`.** It holds the token descriptions, the pairs to measure contrast for, and the type style groups with sample text. To change a description, edit this file, not the design system.
- **What is generated**
  - every value
  - contrast figures for the three themes (기본 default · 다크 dark · 선명한 화면 high contrast), computed the same way as the contrast gate
  - below-threshold notes. Failures of original KRDS values are identified by high-contrast mode and the `tokens/contrast.yaml` exceptions.
  - the 3:1 boundary classification
  - white and black contrast for palette colors
  - type style descriptions
- **When you add a token**, add its description to this file too. If it is missing, `validate.py` reports an error.
- **Uploading (design-sync) is done by a person**, after checking the output folder. Component previews (components/ in the design system) are outside this script's scope.
