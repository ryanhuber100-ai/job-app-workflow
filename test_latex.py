import json
import os
from pathlib import Path
import tempfile
import unittest

import jobhunt as j
import resume_latex as latex


class LatexTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve() / "sample"
        j.demo(self.home)
        self.profile = j.load_profile(self.home)
        self.profile.update(name="Jo O'Brien", email="j_o@example.invalid", portfolio="https://example.invalid/a_b")
        self.day = j.today(self.profile)
        self.data = json.loads((j.TEMPLATES / "resume.example.json").read_text(encoding="utf-8"))

    def build(self, variant):
        j.save_json(self.home / "resume.json", self.data)
        return j.resume_build(self.home, self.profile, self.day, "resume.json", variant,
                              os.getenv("LATEX_TEST") == "cached")

    def test_plain_text_only(self):
        data = dict(self.data, name="Jo", email="jo@example.invalid", headline=r"R&D 50% #1 \input{x} ^^")
        src, expected, links, _ = latex.generate(data)
        self.assertIn(r"R\&D 50\% \#1 \textbackslash{}input\{x\}", src)
        self.assertNotIn("^^", src)
        self.assertEqual(expected[1], data["headline"])
        self.assertEqual(links, ["mailto:jo@example.invalid"])
        for url in ["http://example.invalid", r"https://example.invalid/}\input{x}"]:
            with self.assertRaises(ValueError):
                latex.generate(dict(data, link=url))

    def test_private_inputs(self):
        with self.assertRaises(ValueError):
            self.build("../escape")
        self.data["email"] = "other@example.invalid"
        with self.assertRaises(ValueError):
            self.build("one")
        del self.data["email"], self.data["blocks"][1]["source"]
        with self.assertRaises(ValueError):
            self.build("two")

    @unittest.skipUnless(os.getenv("LATEX_TEST"), "Set LATEX_TEST=1 or cached for real builds")
    def test_render_repeat_and_packet(self):
        pdf = self.build("one")
        self.assertEqual(pdf.read_bytes(), self.build("two").read_bytes())
        self.assertTrue((pdf.parent / "preview.png").is_file())
        with self.assertRaises(FileExistsError):
            self.build("one")

        def packet():
            return j.packet(self.home, self.profile, self.day, "Example Co", "2", "one/Resume.pdf")

        self.assertTrue((packet() / "manifest.json").is_file())
        pdf.write_bytes(pdf.read_bytes() + b"changed")
        with self.assertRaises(ValueError):
            packet()

    @unittest.skipUnless(os.getenv("LATEX_TEST"), "Set LATEX_TEST=1 or cached for real builds")
    def test_hold_bad_output(self):
        blocks = self.data["blocks"]
        for revision, content in [("overflow", blocks * 2), ("short", blocks[:2]),
                                  ("glyph", blocks + [dict(kind="text", text="\U0001f984", source="test")])]:
            with self.subTest(revision=revision):
                self.data["blocks"] = content
                with self.assertRaises(ValueError):
                    self.build(revision)
                self.assertFalse((self.home / "materials" / revision / "Resume.pdf").exists())
