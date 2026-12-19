"""scripts/build_tokens.py 테마 구조 시험."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_tokens as bt  # noqa: E402
import contrast_gate as gate  # noqa: E402

SCHEMA = json.loads((REPO / "schema/theme.schema.json").read_text(encoding="utf-8"))


def write_theme(d: Path, name: str, overrides: dict, extends=None) -> Path:
    p = d / f"{name}.theme.json"
    p.write_text(json.dumps({"name": name, "extends": extends, "overrides": overrides}, ensure_ascii=False), encoding="utf-8")
    return p


class ThemeFiles(unittest.TestCase):
    def test_repo_themes_match_schema(self):
        for p in sorted((REPO / "themes").glob("*.theme.json")):
            errs = list(Draft202012Validator(SCHEMA).iter_errors(json.loads(p.read_text(encoding="utf-8"))))
            self.assertEqual(errs, [], f"{p.name}: {[e.message for e in errs]}")

    def test_default_build_matches_committed(self):
        """zinc 테마 산출물이 커밋된 tokens.css·tokens.json 과 같다(구조 변경 전과 바이트 동일)."""
        tokens = bt.build()
        self.assertEqual(bt.build_css(tokens), (REPO / "tokens/build/tokens.css").read_text(encoding="utf-8"))
        self.assertEqual(json.dumps(tokens, ensure_ascii=False, indent=2) + "\n",
                         (REPO / "tokens/ux-baseline.tokens.json").read_text(encoding="utf-8"))


class ThemeLoading(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_extends_child_wins(self):
        p = write_theme(self.d, "child", {"palette.light.primary.50": {"$value": "#4f46e5", "source": "시험"}},
                        extends=str(REPO / "themes/zinc.theme.json"))
        css = bt.build_css(bt.build(p))
        self.assertIn("--palette-primary-50: #4f46e5;", css)
        # 물려받은 값(zinc 회색)은 그대로
        self.assertIn("--palette-gray-90: #18181b;", css)
        # 선명한 화면 블록은 테마와 무관하게 같다
        base = bt.build_css(bt.build())
        block = lambda c: c[c.index(':root[data-theme="high-contrast"]'):c.index("/* PC(")]
        self.assertEqual(block(css), block(base))

    def test_high_contrast_is_locked(self):
        p = write_theme(self.d, "bad", {"theme.high-contrast.color.text.basic": {"$value": "#ffffff", "source": "시험"}})
        with self.assertRaisesRegex(ValueError, "공통 모드"):
            bt.load_theme(p)
        with self.assertRaisesRegex(ValueError, "공통 모드"):
            bt.load_theme(write_theme(self.d, "bad2", {"palette.high-contrast.gray.0": {"$value": "#000000", "source": "시험"}}))

    def test_unknown_token_and_bad_ref(self):
        with self.assertRaisesRegex(KeyError, "덮어쓸 토큰 없음"):
            bt.build(write_theme(self.d, "t1", {"palette.light.primary.55": {"$value": "#000000", "source": "시험"}}))
        with self.assertRaisesRegex(KeyError, "참조 대상 없음"):
            bt.build(write_theme(self.d, "t2", {"theme.light.color.link.default": {"$value": "{palette.light.nope.10}", "source": "시험"}}))

    def test_extends_cycle(self):
        a = self.d / "a.theme.json"
        b = self.d / "b.theme.json"
        a.write_text(json.dumps({"name": "a", "extends": str(b), "overrides": {}}), encoding="utf-8")
        b.write_text(json.dumps({"name": "b", "extends": str(a), "overrides": {}}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "순환"):
            bt.load_theme(a)

    def test_cli_non_default_theme_needs_outputs(self):
        p = write_theme(self.d, "child", {}, extends="zinc")
        r = subprocess.run([sys.executable, str(REPO / "scripts/build_tokens.py"), "--theme", str(p)], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        out_css, out_json = self.d / "t.css", self.d / "t.json"
        r = subprocess.run([sys.executable, str(REPO / "scripts/build_tokens.py"), "--theme", str(p),
                            "--out-css", str(out_css), "--out-json", str(out_json)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(out_css.read_text(encoding="utf-8"), (REPO / "tokens/build/tokens.css").read_text(encoding="utf-8"))


YELLOW = ["#fefce8", "#fef9c3", "#fef08a", "#fde047", "#facc15", "#facc15", "#eab308", "#ca8a04", "#a16207", "#854d0e", "#422006"]
STEPS = ["5", "10", "20", "30", "40", "50", "60", "70", "80", "90", "95"]


class ContrastGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.cfg = gate.load_config()

    def tearDown(self):
        self.tmp.cleanup()

    def test_zinc_has_no_fixes_and_only_known_exceptions(self):
        fixes: list = []
        tokens = bt.build(fixes=fixes)
        self.assertEqual(fixes, [])
        vals = bt.mode_values(tokens)
        res = gate.evaluate(vals, gate.collect_pairs(self.cfg, tokens=set(vals["light"])), self.cfg)
        self.assertEqual(gate.failures(res), [])
        self.assertEqual(sorted((r.mode, r.pair.fg, r.pair.bg) for r in res if not r.ok),
                         sorted((e["mode"], e["fg"], e["bg"]) for e in self.cfg["exceptions"]))
        self.assertEqual(gate.stale_exceptions(res, self.cfg), [])

    def test_hover_rules_inherit_text_color(self):
        pairs = gate.collect_pairs(self.cfg)
        self.assertIn(gate.Pair("text", "color-text-on-primary", "color-button-primary-fill-hover"), pairs)
        self.assertIn(gate.Pair("text", "color-text-on-primary", "color-button-primary-fill-pressed"), pairs)

    def test_light_brand_is_fixed_and_states_stay_ordered(self):
        p = write_theme(self.d, "yellow", {f"palette.light.primary.{k}": {"$value": v, "source": "시험"} for k, v in zip(STEPS, YELLOW)},
                        extends="zinc")
        fixes: list = []
        tokens = bt.build(p, fixes)
        fixed = {f["token"] for f in fixes}
        self.assertIn("color-button-primary-fill", fixed)
        vals = bt.mode_values(tokens)["light"]
        steps = [float(vals[f"color-button-primary-fill{s}"].split("-")[-1].rstrip(")")) for s in ("", "-hover", "-pressed")]
        self.assertTrue(steps[0] < steps[1] < steps[2], steps)
        self.assertGreaterEqual(gate.pair_ratio(vals, "color-text-on-primary", "color-button-primary-fill"), 4.5)
        # 선명한 화면은 보정 대상이 아니고 값도 그대로다
        self.assertTrue(all(f["mode"] == "light" for f in fixes))
        self.assertEqual(bt.mode_values(tokens)["high-contrast"]["color-button-primary-fill"],
                         bt.mode_values(bt.build())["high-contrast"]["color-button-primary-fill"])

    def test_unfixable_family_fails(self):
        p = write_theme(self.d, "flat", {f"palette.light.primary.{k}": {"$value": "#facc15", "source": "시험"} for k in STEPS},
                        extends="zinc")
        with self.assertRaises(bt.ContrastError):
            bt.build(p)


class DarkMode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tokens = bt.build()
        cls.vals = bt.mode_values(cls.tokens)
        cls.css = bt.build_css(cls.tokens)

    def test_mirror_step(self):
        gray = ["0", "5", "10", "20", "30", "40", "50", "60", "70", "80", "90", "95", "100"]
        self.assertEqual([bt.mirror_step(gray, x) for x in ("0", "5", "30", "50", "95")], ["100", "95", "70", "50", "5"])
        self.assertEqual(bt.mirror_step(["10", "30", "50", "70", "90"], "20"), "70")   # 없는 단계는 가장 가까운 단계

    def test_dark_values(self):
        d = self.vals["dark"]
        self.assertEqual(d["color-text-basic"], "var(--palette-gray-5)")          # zinc 테마 선택
        self.assertEqual(d["color-border-gray"], "var(--palette-gray-70)")        # 규칙으로 뒤집음(30 → 70)
        self.assertEqual(d["color-text-inverse-static"], self.vals["light"]["color-text-inverse-static"])  # static 은 그대로
        self.assertEqual(d["color-text-on-primary"], "var(--palette-gray-90)")    # 결정 (나): 다크 주조 채움 위 zinc-900
        self.assertEqual(self.vals["light"]["color-text-on-primary"], "var(--palette-gray-0)")
        self.assertEqual(self.vals["high-contrast"]["color-text-on-primary"], "var(--palette-hc-gray-0)")

    def test_css_order_and_selectors(self):
        i_media = self.css.index("@media (prefers-color-scheme: dark)")
        i_attr = self.css.index(':root[data-color-scheme="dark"] {')
        i_hc = self.css.index(':root[data-theme="high-contrast"] {')
        self.assertLess(i_media, i_attr)
        self.assertLess(i_attr, i_hc)                       # 선명한 화면이 뒤 — 같은 우선순위에서 이긴다
        self.assertIn(':root:not([data-color-scheme="light"]) {', self.css)
        self.assertIn("color-scheme: dark;", self.css[i_hc:])  # KRDS 선명한 화면은 검은 바탕

    def test_dark_contrast_all_pass(self):
        cfg = gate.load_config()
        res = gate.evaluate({"dark": self.vals["dark"]}, gate.collect_pairs(cfg, tokens=set(self.vals["light"])), cfg)
        self.assertEqual(gate.failures(res), [])
        self.assertFalse([r for r in res if not r.ok])     # 다크는 예외 없이 통과

    def test_other_brand_gets_dark_automatically(self):
        with tempfile.TemporaryDirectory() as d:
            p = write_theme(Path(d), "yellow", {f"palette.light.primary.{k}": {"$value": v, "source": "시험"} for k, v in zip(STEPS, YELLOW)},
                            extends="zinc")
            fixes: list = []
            vals = bt.mode_values(bt.build(p, fixes))
            self.assertGreaterEqual(gate.pair_ratio(vals["dark"], "color-text-on-primary", "color-button-primary-fill"), 4.5)


if __name__ == "__main__":
    unittest.main()
