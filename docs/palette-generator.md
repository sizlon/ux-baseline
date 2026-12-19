**English** | [한국어](palette-generator.ko.md)

# Palette generator — algorithm specification (version 1)

Generates an 11-step palette from one base color. It is rule-based and deterministic: the same input always gives the same output, and no AI or randomness is involved.

- Implementation (canonical): `scripts/palette_gen.py`
- Expected output: `tests/vectors/palette-generator.json`
  - Other implementations (e.g. the claude.ai picker tool) must produce identical hex values for every case in this file.
- If you change a constant, bump `ALGORITHM_VERSION` and update this document and the vectors (`python scripts/palette_gen.py --write-vectors`) together.

## 1. Input and output

| Input | Value | Default |
|---|---|---|
| base color | `#rrggbb`. `#rgb` is expanded; the output `input` is 6 lowercase digits | — |
| `variant` | `muted` · `default` · `vivid` | `default` |
| `anchor` | `auto`, a KRDS step (`5` `10` `20` … `90` `95`), a Tailwind name (`100` `200` … `900` `950`) | `auto` |

- How `anchor` is read: if it is in the KRDS step list, it is a KRDS step. So `"50"` is KRDS 50 (= Tailwind 500). Give Tailwind 50 as KRDS `"5"`.
- The output is 11 hex steps.

| KRDS | 5 | 10 | 20 | 30 | 40 | 50 | 60 | 70 | 80 | 90 | 95 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Tailwind | 50 | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900 | 950 |

## 2. Constants

| Step | Target lightness `L_TARGET` (OKLCH L) | Relative chroma curve `REL_CURVE` |
|---|---|---|
| 5 | 0.975 | 0.60 |
| 10 | 0.935 | 0.70 |
| 20 | 0.880 | 0.80 |
| 30 | 0.810 | 0.90 |
| 40 | 0.720 | 0.95 |
| 50 | 0.640 | 1.00 |
| 60 | 0.570 | 1.00 |
| 70 | 0.500 | 1.00 |
| 80 | 0.430 | 0.95 |
| 90 | 0.370 | 0.90 |
| 95 | 0.270 | 0.85 |

| Name | Value | Meaning |
|---|---|---|
| `VARIANTS` | muted **0.80**, default **1.00**, vivid **1.20** | multiplies the relative chroma |
| `GAMUT_EPS` | 1e-9 | tolerance when deciding whether a color is inside sRGB |
| `BISECT_STEPS` | 30 | number of bisection iterations |
| `CMAX_HI` | 0.5 | upper bound of the maximum-chroma search |

**Relative chroma** is C / Cmax(L, H), where Cmax is the largest chroma sRGB can show at that lightness and hue. Multiplying absolute chroma by a factor would clip already-saturated colors at the sRGB boundary so the variants would stop differing; relative chroma avoids that.

## 3. Color space conversion

All arithmetic uses IEEE 754 double precision (64-bit).

**sRGB ↔ linear sRGB** (channel values 0–1)
- to linear: `c / 12.92` if `c <= 0.04045`, otherwise `((c + 0.055) / 1.055) ^ 2.4`
- to sRGB: `12.92 * x` if `x <= 0.0031308`, otherwise `1.055 * x ^ (1/2.4) - 0.055`

**linear sRGB ↔ OKLab**: Björn Ottosson, "A perceptual color space for image processing" (published 2020-12-23, matrices updated 2021-01-25), https://bottosson.github.io/posts/oklab/ (original checked 2026-12-19). The code is public domain or MIT licensed.

```
l = 0.4122214708*r + 0.5363325363*g + 0.0514459929*b
m = 0.2119034982*r + 0.6806995451*g + 0.1073969566*b
s = 0.0883024619*r + 0.2817188376*g + 0.6299787005*b
l_ = cbrt(l); m_ = cbrt(m); s_ = cbrt(s)
L = 0.2104542553*l_ + 0.7936177850*m_ - 0.0040720468*s_
a = 1.9779984951*l_ - 2.4285922050*m_ + 0.4505937099*s_
b = 0.0259040371*l_ + 0.7827717662*m_ - 0.8086757660*s_
```
```
l_ = L + 0.3963377774*a + 0.2158037573*b
m_ = L - 0.1055613458*a - 0.0638541728*b
s_ = L - 0.0894841775*a - 1.2914855480*b
l = l_^3; m = m_^3; s = s_^3            (computed as l_*l_*l_)
r = +4.0767416621*l - 3.3077115913*m + 0.2309699292*s
g = -1.2684380046*l + 2.6097574011*m - 0.3413193965*s
b = -0.0041960863*l - 0.7034186147*m + 1.7076147010*s
```

`cbrt` is the real cube root: `math.cbrt` in Python, `Math.cbrt` in JavaScript.

**OKLab ↔ OKLCH**
- `C = hypot(a, b)`
- `H = atan2(b, a)` converted to degrees, then `mod 360` (result ≥ 0). If `C < 1e-4`, `H = 0`.
- `a = C * cos(H)`, `b = C * sin(H)`, with the angle converted to radians.

**Inside sRGB (in_gamut)**: linear r, g, b are all ≥ `-1e-9` and ≤ `1 + 1e-9`.

**To hex**
1. Convert the linear value to sRGB.
2. Clamp to [0, 1].
3. Make an integer with `floor(x * 255 + 0.5)` (0.5 rounds up).
4. Write two lowercase hex digits.

## 4. Generation procedure

1. **Normalize the base color**: read the input hex as 0–1 and convert back with `round(c*255)` to get `input` (6 lowercase digits).
2. **Compute OKLCH**: convert `input` to OKLCH `(L0, C0, H0)`.
3. **Anchor step**
   - If `anchor` is `auto`, the step with the smallest `|L_TARGET[s] - L0|`. On a tie, the earlier (lighter) step in the table.
   - Otherwise the given step.
4. **Step lightness** `L[s]`: the anchor step is `L0`. The other steps keep both ends fixed (step 5 0.975, step 95 0.270) and are moved piecewise-linearly.
   - Steps lighter than the anchor: `0.975 + (L_TARGET[s] - 0.975) * (L0 - 0.975) / (L_TARGET[a] - 0.975)`
   - Steps darker than the anchor: `0.270 + (L_TARGET[s] - 0.270) * (L0 - 0.270) / (L_TARGET[a] - 0.270)`
   - If the result does not decrease strictly in step order (some step equal or larger), it is an error. Example: white anchored at step 95.
5. **Maximum chroma** `Cmax(L, H)`: start with `lo = 0`, `hi = 0.5` and bisect 30 times.
   - `mid = (lo + hi) / 2`
   - if `(L, mid, H)` is inside sRGB, `lo = mid`, otherwise `hi = mid`
   - the result is `lo`.
6. **Relative chroma of the base color**: `r0 = min(1, C0 / Cmax(L0, H0))`. If Cmax is 0, `r0 = 0`.
7. **Step chroma**
   - `rel = min(1, r0 * REL_CURVE[s] / REL_CURVE[a] * VARIANTS[variant])`
   - `C[s] = rel * Cmax(L[s], H0)`
8. **Step color**
   - If `variant` is `default` and this is the anchor step, use `input` unchanged (to remove round-trip error).
   - Otherwise convert `(L[s], C[s], H0)` to hex. After step 7 the chroma is already ≤ Cmax, so it is normally inside sRGB.
   - If rounding error puts it outside, reduce only C the same way (lo = 0, hi = C, 30 iterations).
   - The hue H is `H0` at every step.

## 5. Choosing a candidate (muted · default · vivid)

- Three sets from the same base color that differ only in `variant`. Lightness is identical across the three; only chroma differs.
- muted is relative chroma × 0.8, so it is less intense. Even the anchor step's color has lower chroma than the base color.
- vivid is × 1.2, but relative chroma never exceeds 1 (the sRGB limit).
  - For colors already at the sRGB boundary (e.g. #4f46e5, #f97316), vivid and default are almost the same.
  - The paler or less saturated the color, the larger the difference.
- Preview: `python scripts/palette_gen.py "#4f46e5" [--anchor 500] [--json]`

## 6. Using it in a theme file

```json
{
  "name": "sizlon",
  "extends": "zinc",
  "brand": {
    "variant": "default",
    "colors": { "primary": "#4f46e5", "point": "#f97316" },
    "anchor": { "primary": "500" }
  },
  "overrides": {}
}
```

- **Families**: primary, secondary, danger, warning, success, information, point. gray · alpha · graphic are not generated.
- **Override order**: values of the parent theme (extends) → values generated from this theme's `brand` → this theme's `overrides`.
  - **Manual escape hatch**: to hand-tune a single step, put `palette.light.<family>.<step>` in `overrides`.
- **When the primary color must be exactly the button color**: KRDS semantic tokens use `primary.50` as the primary color (button fill `color-button-primary-fill`). In that case set `anchor` to `"500"` (= KRDS 50). With `auto` the base color goes to the step with the nearest lightness, so a different step's color may end up in the primary slot.
- **Dark mode**: derived automatically from the generated light palette (`derive_dark` in `scripts/build_tokens.py`).

## 7. Contrast correction rules (after generation, at build time)

The generator does not look at contrast. `scripts/build_tokens.py` checks and corrects contrast at build time against `tokens/contrast.yaml`.

- **Pairs**: text · icon · control boundary ↔ background combinations actually used together in component CSS (`scripts/contrast_gate.py`). Computed per mode (light · dark · high contrast).
- **Computation**: WCAG 2.x relative luminance contrast.
  - Translucent colors are composited onto the background beneath. A translucent background is first composited onto the page background.
  - The result is **truncated** at the first decimal place (4.49 → 4.4).
- **Thresholds**
  - text 4.5:1, high contrast 7:1
  - icons · control boundaries · chart colors 3:1
  - disabled tokens are excluded
- **What is corrected**: only modes a theme can change (light · dark). High contrast is a shared mode and is not corrected.
- **How**
  1. For each failing pair, text on a fill (names containing `inverse` · `static` · `-on-`) moves **the background (fill)**; otherwise the text or icon moves.
  2. Within the palette family the token points to, try steps starting from the one nearest the current step (on a tie, the earlier step in the table). Pick the first step that passes every pair that token appears in.
  3. If no step passes, the build fails.
  4. If the default · hover · pressed tokens end up on the same step after correction, spread them at least one step apart in the original direction (darker) (COLOR-007). If that hits the end of the scale, the build fails.
- **Known failures** (original KRDS values) are listed with reasons under `exceptions` in `tokens/contrast.yaml`. Any failure not in the list fails the build.
- **Correction log**: in the build output, in `--report <file>`, and in the token's `$extensions["ux-baseline.contrast-fix"]`.

## 8. Test vectors

Contents of `tests/vectors/palette-generator.json`:

- `algorithm`: algorithm version
- `cases[]`:
  - `input`, `variant`, `anchor_option` (inputs; `auto` or a Tailwind name)
  - `anchor` (the resolved KRDS step), `input_oklch`
  - `steps.<KRDS step>`: `{hex, tailwind, oklch:[L, C, H]}`. oklch is rounded to 6 decimals.
- 10 input colors × 3 variants, plus 3 colors with an explicit anchor × 3 variants: 39 cases in total. White, black and a near-neutral (#18181b) are included.
- **Match criterion**: every hex must be identical. oklch is for reference (within 1e-6).
- `python -m unittest tests.test_palette_gen` checks that the canonical implementation matches the vectors. `node scripts/palette_gen.check.mjs` is an independent JavaScript implementation written from this specification alone.
