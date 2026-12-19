import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import build_tokens as bt  # noqa: E402


def pack(**kw):
    return {"lang": "xx", "name": "x", "font_family": ["X", "sans-serif"], "word_break": "normal", "direction": "ltr", **kw}


class LocalePacks(unittest.TestCase):
    def test_repo_packs(self):
        packs = {p["lang"]: p for p in bt.load_locales()}
        self.assertEqual(set(packs), {"ko", "en", "ja"})
        self.assertEqual(packs["ko"]["font_family"][0], "Pretendard")
        self.assertEqual(packs["en"]["font_family"][0], "Inter")
        self.assertEqual(packs["ja"]["font_family"][0], "Noto Sans JP")
        self.assertEqual([p["lang"] for p in packs.values() if p["word_break"] == "keep-all"], ["ko"])

    def test_checks(self):
        with self.assertRaisesRegex(ValueError, "TYPO-030"):
            bt.check_locale(pack(font_family=["X", "Y"]), "t")
        with self.assertRaisesRegex(ValueError, "TYPO-017"):
            bt.check_locale(pack(lang="ja", word_break="keep-all"), "t")
        with self.assertRaises(ValueError):  # TYPO-004 줄 간격 1.5 이상(스키마 minimum)
            bt.check_locale(pack(line_height=1.2), "t")
        bt.check_locale(pack(lang="ko", word_break="keep-all", line_height=1.6), "t")

    def test_file_name_must_match_lang(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "en.pack.json").write_text(json.dumps(pack(lang="ja")), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "<lang>.pack.json"):
                bt.load_locales(Path(d))

    def test_css_blocks(self):
        css = bt.build_css(bt.build())
        blocks = dict(re.findall(r'\[lang\|="(\w+)"\] \{([^}]*)\}', css))
        self.assertEqual(set(blocks), {"ko", "en", "ja"})
        self.assertIn("word-break: keep-all;", blocks["ko"])
        for lang in ("en", "ja"):  # 한국어 안의 다른 언어가 keep-all 을 물려받지 않게 끊는다
            self.assertIn("word-break: normal;", blocks[lang])
        # keep-all 은 ko 블록에만
        self.assertEqual(css.count("word-break: keep-all"), 1)

    def test_base_token_matches_default_pack(self):
        t = bt.build()
        ko = next(p for p in bt.load_locales() if p["lang"] == "ko")
        self.assertEqual(t["font"]["family"]["base"]["$value"], ko["font_family"])


class ThemeLocales(unittest.TestCase):
    def write(self, d, name, data):
        p = Path(d) / f"{name}.theme.json"
        p.write_text(json.dumps({"name": name, **data}), encoding="utf-8")
        return p

    def test_theme_font_overrides_pack_and_token(self):
        with tempfile.TemporaryDirectory() as d:
            self.write(d, "parent", {"extends": "zinc", "overrides": {}, "locales": {"ko": {"font_family": ["Brand KR", "sans-serif"]}}})
            child = self.write(d, "child", {"extends": str(Path(d) / "parent.theme.json"), "overrides": {}, "locales": {"en": {"line_height": 1.6}}})
            packs: list = []
            t = bt.build(child, None, packs)
            by = {p["lang"]: p for p in packs}
            self.assertEqual(by["ko"]["font_family"], ["Brand KR", "sans-serif"])  # 부모에서 물려받음
            self.assertEqual(by["en"]["line_height"], 1.6)
            self.assertEqual(t["font"]["family"]["base"]["$value"], ["Brand KR", "sans-serif"])
            css = bt.build_css(t, packs)
            self.assertIn('--font-family-base: "Brand KR", sans-serif;', css)
            self.assertIn("--font-line-height-base: 1.6;", css)

    def test_theme_errors(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, "a", {"extends": "zinc", "overrides": {"font.family.base": {"$value": ["X", "sans-serif"], "source": "t"}}})
            with self.assertRaisesRegex(ValueError, "locales"):
                bt.build(p)
            p = self.write(d, "b", {"extends": "zinc", "overrides": {}, "locales": {"fr": {"line_height": 1.6}}})
            with self.assertRaisesRegex(KeyError, "fr"):
                bt.build(p)
            p = self.write(d, "c", {"extends": "zinc", "overrides": {}, "locales": {"ja": {"word_break": "keep-all"}}})
            with self.assertRaisesRegex(ValueError, "word_break"):  # 스키마: 테마가 바꿀 수 있는 것은 font_family·line_height 뿐
                bt.build(p)
            p = self.write(d, "e", {"extends": "zinc", "overrides": {}, "locales": {"ko": {"font_family": ["X"]}}})
            with self.assertRaises(ValueError):
                bt.build(p)


class BundledFonts(unittest.TestCase):
    DIR = REPO / "tokens/fonts/pretendard"

    def test_license_and_checksums(self):
        lic = (self.DIR / "LICENSE.txt").read_text(encoding="utf-8")
        self.assertIn("SIL Open Font License, Version 1.1", lic)
        self.assertIn("Reserved Font Name Pretendard", lic)
        sums = dict(line.split()[::-1] for line in (self.DIR / "SHA256SUMS").read_text().splitlines())
        files = sorted(x.name for x in self.DIR.glob("*.woff2"))
        self.assertEqual(sorted(sums), files)
        self.assertEqual(len(files), 184)
        for name, digest in sums.items():
            self.assertEqual(hashlib.sha256((self.DIR / name).read_bytes()).hexdigest(), digest, name)

    def test_fonts_css(self):
        css = (REPO / "tokens/fonts.css").read_text(encoding="utf-8")
        self.assertIn("SIL Open Font License 1.1", css.split("*/")[0])
        faces = re.findall(r"@font-face \{([^}]*)\}", css)
        self.assertEqual(len(faces), 184)
        hangul = set()
        for f in faces:
            src = re.findall(r'url\("([^"]+)"\) format\("(\w+)"\)', f)
            self.assertEqual(len(src), 1)  # PERF-003 WOFF2 하나
            self.assertEqual(src[0][1], "woff2")
            self.assertTrue((REPO / "tokens" / src[0][0]).exists(), src[0][0])  # fonts.css 기준 상대 경로
            self.assertIn("font-display: swap;", f)  # PERF-001
            if "font-weight: 400;" in f:
                for part in re.search(r"unicode-range: ([^;]+);", f).group(1).split(","):
                    a, _, b = part.strip()[2:].partition("-")
                    lo, hi = int(a, 16), int(b or a, 16)
                    hangul.update(range(max(lo, 0xAC00), min(hi, 0xD7A3) + 1))
        self.assertEqual(len(hangul), 0xD7A3 - 0xAC00 + 1)  # PERF-002 한글 음절 전체


if __name__ == "__main__":
    unittest.main()
