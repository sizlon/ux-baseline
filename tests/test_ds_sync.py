import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import ds_sync as ds  # noqa: E402

CSS = (REPO / "tokens/build/tokens.css").read_text(encoding="utf-8")
FONTS = (REPO / "tokens/fonts.css").read_text(encoding="utf-8")


def mini_css(root: dict, dark: dict | None = None, hc: dict | None = None) -> str:
    blk = lambda sel, d: [f"{sel} {{", *[f"  --{k}: {v};" for k, v in d.items()], "}"]  # noqa: E731
    lines = blk(":root", root) + blk(':root[data-color-scheme="dark"]', dark or {"x-dummy": "0"}) \
        + blk(':root[data-theme="high-contrast"]', hc or {"x-dummy": "0"})
    return "\n".join(lines) + "\n"


def mini_content(tokens: dict, themes=("light", "dark", "high-contrast")) -> dict:
    return {"name": "T", "version": 1, "themes": [{"id": t, "name": t} for t in themes],
            "groups": {"color": {"tokens": tokens}}, "type": {"groups": []}}


class RepoBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = ds.load_content()
        cls.out, cls.report = ds.build(cls.content, CSS, FONTS, synced="2026-01-01", ref="test")

    def test_three_themes_and_values(self):
        self.assertEqual([t["id"] for t in self.out["color"]["themes"]], ["light", "dark", "high-contrast"])
        by = {t["name"]: t for t in self.out["color"]["tokens"]}
        bg = by["color-background-white"]["value"]
        self.assertEqual(set(bg), {"light", "dark", "high-contrast"})
        self.assertEqual(bg["light"], "{palette-gray-0}")
        for t in self.out["color"]["tokens"]:  # 같은 값이면 한 값, 다르면 모드별
            if isinstance(t["value"], dict):
                self.assertGreater(len(set(t["value"].values())), 1, t["name"])

    def test_usage_generated(self):
        for g, v in self.out.items():
            if isinstance(v, dict) and "tokens" in v:
                for t in v["tokens"]:
                    self.assertNotRegex(t["usage"], r"\{(contrast|warn|border|white_black)\}", t["name"])
        by = {t["name"]: t["usage"] for t in self.out["color"]["tokens"]}
        self.assertRegex(by["color-background-white"], r"\(기본 / 다크 / 선명한 화면\): color-text-basic [\d.]+:1 / [\d.]+:1 / [\d.]+:1")
        self.assertRegex(by["palette-gray-0"], r"흰색 대비 1:1, 검정 대비 21:1")

    def test_contrast_matches_gate_math(self):
        import contrast_gate as cg
        vals = ds.mode_values(ds.parse_css(CSS), ["light", "dark", "high-contrast"])
        by = {t["name"]: t["usage"] for t in self.out["color"]["tokens"]}
        nums = [ds.fmt(cg.pair_ratio(vals[m], "color-text-basic", "color-background-white")) for m in ("light", "dark", "high-contrast")]
        self.assertIn("color-text-basic " + " / ".join(nums), by["color-background-white"])

    def test_known_misses_are_krds(self):
        # 대비 게이트 예외와 같은 짝만 기준 미달로 표시된다(모두 KRDS 원본)
        self.assertEqual(set(self.report), {
            "color-text-inverse-static", "color-action-secondary-active", "color-element-point", "color-element-danger",
            "color-element-information", "color-graphic-blue-dark", "color-graphic-blue-darker", "color-graphic-red",
            "color-graphic-red-darker"})
        by = {t["name"]: t["usage"] for t in self.out["color"]["tokens"]}
        self.assertIn("⚠ 기준 미달 — 원본(KRDS) 값 그대로 둔다: color-surface-white 기본 1.8:1.", by["color-graphic-red"])
        self.assertNotIn("이 조합으로 쓰지 않는다", json.dumps(self.out, ensure_ascii=False))

    def test_pc_and_hc_tokens_resolve(self):
        size = {t["name"]: t["value"] for t in self.out["fontSize"]["tokens"]}
        self.assertEqual(size["font-size-display-large"], "2.75rem")
        self.assertEqual(size["font-size-display-large-pc"], "3.75rem")
        bw = {t["name"]: t["value"] for t in self.out["borderWidth"]["tokens"]}
        self.assertNotEqual(bw["border-width-variable-regular"], bw["border-width-variable-regular-high-contrast"])

    def test_type_and_fonts(self):
        ty = self.out["type"]
        self.assertTrue(ty["families"]["family-base"].startswith("Pretendard,"))
        self.assertEqual(len(ty["fonts"]), 184)
        self.assertTrue(all(f["family"] == "Pretendard" and f["file"].startswith("fonts/pretendard/") and f["unicodeRange"] for f in ty["fonts"]))
        dl = ty["groups"][0]["styles"][0]
        self.assertEqual((dl["name"], dl["fontWeight"], dl["lineHeight"]), ("display-large", 700, 1.5))
        self.assertIn("font-size-display-large-pc(3.75rem)", dl["usage"])

    def test_css(self):
        css = ds.render_css(self.out)
        blocks = re.findall(r'^([:\[][^{]*)\{', css, re.M)
        self.assertEqual([b.strip() for b in blocks[:4]], [':root, [data-theme="light"]', '[data-theme="dark"]', '[data-theme="high-contrast"]', ":root"])
        dark = css.split('[data-theme="dark"] {')[1].split("}")[0]
        self.assertNotIn("--palette-gray-0:", dark)  # 한 값 토큰은 모드 블록에 쓰지 않는다
        self.assertIn("--color-background-white: var(--palette-gray-95);", dark)
        self.assertEqual(css.count("@font-face"), 184)
        self.assertIn("unicode-range:", css)

    def test_deterministic_and_cli(self):
        again, _ = ds.build(ds.load_content(), CSS, FONTS, synced="2026-01-01", ref="test")
        self.assertEqual(again, self.out)
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            r = subprocess.run([sys.executable, str(REPO / "scripts/ds_sync.py"), "--out", d, "--date", "2026-01-01"], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((Path(d) / "fonts/pretendard/LICENSE.txt").exists())
            written = json.loads((Path(d) / "tokens.json").read_text(encoding="utf-8"))
            self.assertEqual(written["meta"]["synced"], "2026-01-01")
            self.assertEqual((Path(d) / "tokens.css").read_text(encoding="utf-8"), ds.render_css(written))


class Rules(unittest.TestCase):
    ROOT = {"palette-w": "#ffffff", "palette-k": "#000000", "palette-g": "#767676", "palette-l": "#eeeeee",
            "color-background-white": "var(--palette-w)", "color-surface-white": "var(--palette-w)", "color-text-basic": "var(--palette-k)",
            "color-text-subtle": "var(--palette-l)", "color-border-x": "var(--palette-g)"}

    def content(self):
        toks = {n: {"usage": "x"} for n in self.ROOT}
        toks["color-text-subtle"] = {"usage": "글자. {contrast}. 기준.{warn}", "contrast": {"role": "fg", "with": ["color-surface-white"]}}
        toks["color-border-x"] = {"usage": "테두리. {contrast}. {border}", "contrast": {"role": "fg", "with": ["color-surface-white"]}}
        return mini_content(toks)

    def test_warn_wording_and_border(self):
        out, rep = ds.build(self.content(), mini_css(self.ROOT), None, synced="-", ref="-")
        by = {t["name"]: t["usage"] for t in out["color"]["tokens"]}
        # 밝은 화면·다크 미달(예외 아님) → "쓰지 않는다", 선명한 화면 미달 → KRDS 원본
        self.assertIn("⚠ 기준 미달 — 원본(KRDS) 값 그대로 둔다: color-surface-white 선명한 화면 1.1:1.", by["color-text-subtle"])
        self.assertIn("⚠ 기준 미달 — 이 조합으로 쓰지 않는다: color-surface-white 기본 1.1:1, color-surface-white 다크 1.1:1.", by["color-text-subtle"])
        self.assertTrue(by["color-border-x"].endswith(ds.BORDER_HI))  # #767676 은 흰 바탕 4.5:1
        root = dict(self.ROOT, **{"palette-g": "#cccccc"})
        out, _ = ds.build(self.content(), mini_css(root), None, synced="-", ref="-")
        self.assertTrue({t["name"]: t["usage"] for t in out["color"]["tokens"]}["color-border-x"].endswith(ds.BORDER_LO))

    def test_dark_values_from_dark_block(self):
        out, _ = ds.build(self.content(), mini_css(self.ROOT, dark={"color-surface-white": "var(--palette-k)"}), None, synced="-", ref="-")
        v = {t["name"]: t["value"] for t in out["color"]["tokens"]}["color-surface-white"]
        self.assertEqual(v, {"light": "{palette-w}", "dark": "{palette-k}", "high-contrast": "{palette-w}"})

    def test_missing_description_and_unknown_pair(self):
        c = self.content()
        del c["groups"]["color"]["tokens"]["palette-l"]
        with self.assertRaisesRegex(KeyError, "설명이 없다: palette-l"):
            ds.build(c, mini_css(self.ROOT), None, synced="-", ref="-")
        c = self.content()
        c["groups"]["color"]["tokens"]["color-text-subtle"]["contrast"]["with"] = ["color-nope"]
        with self.assertRaisesRegex(KeyError, "color-nope"):
            ds.build(c, mini_css(self.ROOT), None, synced="-", ref="-")
        c = self.content()
        c["groups"]["color"]["tokens"]["color-surface-white"] = {"usage": "x"}
        c["groups"]["color"]["tokens"]["color-ghost"] = {"usage": "x"}
        with self.assertRaisesRegex(KeyError, "color-ghost"):
            ds.build(c, mini_css(self.ROOT), None, synced="-", ref="-")

    def test_content_validation(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.yaml"
            import yaml
            c = self.content()
            c2 = copy.deepcopy(c)
            del c2["groups"]["color"]["tokens"]["color-text-subtle"]["contrast"]
            p.write_text(yaml.safe_dump(c2, allow_unicode=True), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "contrast"):
                ds.load_content(p)
            c3 = copy.deepcopy(c)
            c3["themes"] = [{"id": "dark", "name": "d"}, {"id": "light", "name": "l"}]
            p.write_text(yaml.safe_dump(c3, allow_unicode=True), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "light"):
                ds.load_content(p)


if __name__ == "__main__":
    unittest.main()
