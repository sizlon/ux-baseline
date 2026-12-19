import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import shape_check as sc  # noqa: E402


def comp(kind, css, parts=()):
    return {"id": "x", "kind": kind, "css": css,
            "anatomy": [{"part": "루트", "class": "x", "element": "div"}, *parts]}


class ShapeCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.std, cls.vals = sc.load_standards(), sc.root_tokens()

    def errs(self, *a, **k):
        return sc.check_component(comp(*a, **k), self.std, self.vals)

    def test_shape002_formula(self):
        # 높이 × 0.125 → 반올림 → 홀수면 다음 짝수 → 12px 상한
        self.assertEqual([sc.shape002(h) for h in (24, 28, 32, 36, 40, 44, 56, 64, 120)], [4, 4, 4, 6, 6, 6, 8, 8, 12])

    def test_good_control(self):
        self.assertEqual(self.errs("control", ".x { min-block-size: var(--size-height-6); border: var(--border-width-variable-regular) solid var(--color-input-border); border-radius: var(--radius-medium1); }"), [])

    def test_control_wrong_radius_height_border(self):
        e = self.errs("control", ".x { min-block-size: var(--size-height-9); border: var(--border-width-static-regular) solid red; border-radius: var(--radius-small1); }")
        self.assertTrue(any("높이 size-height-9" in m for m in e), e)
        self.assertTrue(any("COLOR-011" in m for m in e), e)
        self.assertTrue(any("반경" in m for m in e), e)

    def test_pill_allowed(self):
        self.assertEqual(self.errs("compact", ".x { min-block-size: var(--size-height-4); border-radius: var(--radius-max); }"), [])

    def test_overlay_needs_shadow(self):
        self.assertTrue(self.errs("overlay", ".x { border-radius: var(--radius-xlarge1); }"))
        self.assertEqual(self.errs("overlay", ".x { border-radius: var(--radius-xlarge1); box-shadow: var(--shadow-4); }"), [])

    def test_part_kind_and_composite_root(self):
        css = ".x { block-size: var(--size-height-11); } .x__b { min-block-size: var(--size-height-6); border-radius: var(--radius-large1); }"
        e = self.errs("composite", css, [{"part": "b", "class": "x__b", "element": "button", "kind": "control"}])
        self.assertEqual(len(e), 1)
        self.assertIn(".x__b", e[0])

    def test_unknown_kind(self):
        self.assertTrue(self.errs("blob", ".x {}"))


if __name__ == "__main__":
    unittest.main()
