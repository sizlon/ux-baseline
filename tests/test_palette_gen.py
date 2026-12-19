import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_tokens as bt  # noqa: E402
import palette_gen as pg  # noqa: E402


class PaletteGenerator(unittest.TestCase):
    def test_vectors_reproduce_exactly(self):
        v = json.loads(pg.VECTORS.read_text(encoding="utf-8"))
        self.assertEqual(v["algorithm"], pg.ALGORITHM_VERSION)
        for case in v["cases"]:
            got = pg.generate(case["input"], case["variant"], case["anchor_option"])
            self.assertEqual({s: x["hex"] for s, x in got["steps"].items()},
                             {s: x["hex"] for s, x in case["steps"].items()}, (case["input"], case["variant"], case["anchor_option"]))
        self.assertEqual(v, pg.build_vectors(), "시험 벡터가 현재 알고리즘과 다르다 — python scripts/palette_gen.py --write-vectors")

    def test_deterministic_and_monotone(self):
        for hx in pg.VECTOR_INPUTS:
            for var in pg.VARIANTS:
                a, b = pg.generate(hx, var), pg.generate(hx, var)
                self.assertEqual(a, b)
                Ls = [a["steps"][s]["oklch"][0] for s in pg.STEPS]
                self.assertTrue(all(Ls[i] > Ls[i + 1] for i in range(len(Ls) - 1)), (hx, var, Ls))

    def test_default_keeps_input_at_anchor(self):
        for hx in pg.VECTOR_INPUTS:
            g = pg.generate(hx)
            self.assertEqual(g["steps"][g["anchor"]]["hex"], hx)
        g = pg.generate("#4f46e5", anchor="500")
        self.assertEqual(g["anchor"], "50")
        self.assertEqual(g["steps"]["50"]["hex"], "#4f46e5")

    def test_variant_chroma_order(self):
        g = pg.candidates("#4f46e5")
        for s in pg.STEPS:
            m, d, v = (g[k]["steps"][s]["oklch"][1] for k in ("muted", "default", "vivid"))
            self.assertLessEqual(m, d + 1e-9, s)
            self.assertLessEqual(d, v + 1e-9, s)
        self.assertLess(g["muted"]["steps"]["50"]["oklch"][1], g["default"]["steps"]["50"]["oklch"][1])

    def test_anchor_parsing_and_rejection(self):
        self.assertEqual(pg.parse_anchor("500"), "50")
        self.assertEqual(pg.parse_anchor("50"), "50")      # KRDS 단계가 우선(Tailwind 50 은 "5")
        self.assertEqual(pg.parse_anchor("950"), "95")
        self.assertIsNone(pg.parse_anchor("auto"))
        with self.assertRaises(ValueError):
            pg.parse_anchor("550")
        with self.assertRaises(ValueError):
            pg.generate("#ffffff", anchor="95")             # 흰색을 가장 어두운 단계에 둘 수 없다

    def test_reference_conversion(self):
        L, C, H = pg.hex_to_oklch("#ff0000")
        self.assertAlmostEqual(L, 0.62796, places=4)
        self.assertAlmostEqual(C, 0.25768, places=4)
        self.assertAlmostEqual(H, 29.2339, places=3)


    def test_independent_js_matches_vectors(self):
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        r = subprocess.run([node, str(REPO / "scripts/palette_gen.check.mjs")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_theme_picker_matches_vectors(self):
        """tools/theme-picker/index.html 의 생성 함수가 시험 벡터와 같은 hex 를 낸다."""
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("node 없음")
        r = subprocess.run([node, str(REPO / "scripts/theme_picker.check.mjs")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class ThemeBrand(unittest.TestCase):
    def write(self, d, name, data):
        p = Path(d) / f"{name}.theme.json"
        p.write_text(json.dumps({"name": name, **data}), encoding="utf-8")
        return p

    def test_brand_generates_and_overrides_win(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, "b", {"extends": "zinc", "brand": {"colors": {"primary": "#4f46e5"}, "anchor": {"primary": "500"}},
                                    "overrides": {"palette.light.primary.95": {"$value": "#000000", "source": "시험"}}})
            ov = bt.load_theme(p)["overrides"]
            self.assertEqual(ov["palette.light.primary.50"]["$value"], "#4f46e5")      # 생성 값이 부모(zinc) 직접 값을 덮는다
            self.assertEqual(ov["palette.light.primary.95"]["$value"], "#000000")      # 같은 파일 직접 지정이 생성 값을 덮는다
            self.assertEqual(ov["palette.light.gray.90"]["$value"], "#18181b")         # 다른 계열은 부모 값 그대로
            fixes: list = []
            bt.build(p, fixes)
            self.assertEqual(fixes, [])

    def test_variant_changes_palette(self):
        with tempfile.TemporaryDirectory() as d:
            ovs = [bt.load_theme(self.write(d, v, {"extends": "zinc", "brand": {"variant": v, "colors": {"primary": "#4f46e5"}}, "overrides": {}}))["overrides"]
                   for v in ("muted", "vivid")]
            self.assertNotEqual(ovs[0]["palette.light.primary.50"]["$value"], ovs[1]["palette.light.primary.50"]["$value"])

    def test_sample_brands_pass_contrast_gate(self):
        # 인디고·오렌지·노랑·초록 × 3변형 × (auto, 500) — 대비 게이트가 보정하거나 통과해야 하고 실패하면 안 된다
        with tempfile.TemporaryDirectory() as d:
            for hx in ("#4f46e5", "#f97316", "#facc15", "#16a34a"):
                for v in pg.VARIANTS:
                    for anchor in ("auto", "500"):
                        p = self.write(d, "s", {"extends": "zinc", "brand": {"variant": v, "colors": {"primary": hx}, "anchor": {"primary": anchor}}, "overrides": {}})
                        try:
                            bt.build(p)
                        except bt.ContrastError as e:
                            self.fail(f"{hx} {v} {anchor}: {e}")

    def test_bad_family(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                bt.load_theme(self.write(d, "x", {"brand": {"colors": {"gray": "#777777"}}, "overrides": {}}))


if __name__ == "__main__":
    unittest.main()
