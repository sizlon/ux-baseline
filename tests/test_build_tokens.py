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


if __name__ == "__main__":
    unittest.main()
