import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import jobhunt as j
import release


class StarterTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "private"
        self.result = j.demo(self.home)
        self.profile = j.load_profile(self.home)
        self.day = j.today(self.profile)

    def test_demo(self):
        self.assertIn("1/3", self.result)
        self.assertIn("verify minimum", self.result)
        self.assertIn("Check priority employer", self.result)
        self.assertIn("Reconcile before retry", self.result)

    def test_wizard(self):
        new = self.home.parent / "new"
        original = self.home / "source" / "notes.txt"
        answers = iter(["Applicant", "someone@example.invalid", "Sample", "Remote|Sample",
                        "eur", "50000", "2", "Design", "designer", str(original)])
        j.setup(new, lambda _: next(answers))
        p = j.load_profile(new)
        self.assertEqual(p["currency"], "EUR")
        self.assertEqual(p["locations"], ["Remote", "Sample"])
        self.assertFalse(p["permissions"]["tracker_write"])
        self.assertEqual(original.read_bytes(), (new / "source" / original.name).read_bytes())
        with self.assertRaisesRegex(ValueError, "inventory"):
            j.check(new, p, self.day)

    def test_safe_init(self):
        with self.assertRaises(ValueError):
            j.init(self.home)
        with self.assertRaises(ValueError):
            j.private_path(j.ROOT / "test")
        (self.home / ".git").mkdir()
        with self.assertRaises(ValueError):
            j.private_path(self.home / "x")

    def test_invalid_config(self):
        for k, v in [("minimum_base", None), ("daily_cap", False), ("email", ""),
                     ("permissions", {"inbox_read": True}), ("sheet_id", "unknown")]:
            j.save_json(self.home / "profile.json", dict(self.profile, **{k: v}))
            with self.assertRaises(ValueError):
                j.load_profile(self.home)

    def test_no_shared_identity(self):
        other = self.home.parent / "other"
        j.init(other)
        with self.assertRaises(ValueError):
            j.load_profile(other)
        self.assertEqual(j.read_table(other, "Applications"), [])

    def add_record(self, company="Another", req="90", channel="portal", receipt="another", status="submitted"):
        j.append(self.home, "Applications", [company, req, "Role", "", "", "", "", "", "",
                 status, self.day.isoformat(), channel, receipt, "", ""])

    def test_duplicate(self):
        self.add_record("EXAMPLE   co", "0")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            j.audit(self.home, self.profile, self.day)

    def test_missing_receipt(self):
        self.add_record(receipt="")
        with self.assertRaisesRegex(ValueError, "Reconcile"):
            j.audit(self.home, self.profile, self.day)

    def test_reused_receipt(self):
        self.add_record(receipt="example-receipt")
        with self.assertRaisesRegex(ValueError, "Reused"):
            j.audit(self.home, self.profile, self.day)

    def test_channel_and_date(self):
        self.add_record(channel="email")
        self.add_record(req="91", receipt="other", status="rejected")
        j.append(self.home, "Outreach", ["Example", "90", "introduction", "team@example.invalid",
                 "sample", "sent", str(self.day), "sent-1", ""])
        text = j.report(self.home, self.profile, self.day)
        self.assertIn("2/3", text)
        self.assertIn("Email applications 1", text)
        self.assertIn("Introductions 1", text)
        other = date.fromordinal(self.day.toordinal() - 1)
        self.assertIn("0/3", j.report(self.home, self.profile, other))

    def test_floor(self):
        r = j.read_table(self.home, "Applications")[2]
        for field, value in [("PaySource", ""), ("Currency", "XXX"), ("BaseLow", ""), ("Location", "")]:
            self.assertNotEqual(j.pay(self.profile, dict(r, **{field: value})), "eligible pay")
        self.assertEqual(j.pay(self.profile, dict(r, BaseLow="60000")), "eligible pay")
        self.assertEqual(j.pay(self.profile, dict(r, BaseLow="5", BaseHigh="6")), "below floor")
        with self.assertRaises(ValueError):
            j.pay(self.profile, dict(r, BaseHigh="1"))

    def test_snapshot_keeps_history(self):
        a = j.snapshot(self.home, self.day, "first")
        b = j.snapshot(self.home, self.day, "next")
        self.assertNotEqual(a, b)
        self.assertEqual(a.read_text(), "first")

    def test_packet_for_ready_row_only(self):
        (self.home / "materials" / "sample.pdf").write_bytes(b"%PDF-1.7 test fixture")
        def prepare(req, filename="sample.pdf"):
            return j.packet(self.home, self.profile, self.day, "Example Co", req, filename)
        folder = prepare("2")
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["review"], "pending")
        self.assertEqual(manifest["application"]["Requisition"], "2")
        self.assertEqual(len(manifest["resume_sha256"]), 64)
        self.assertNotEqual(folder, prepare("2"))
        for req in ("0", "1", "3", "unknown"):
            with self.assertRaises(ValueError):
                prepare(req)
        with self.assertRaises(ValueError):
            prepare("2", "../profile.json")
        self.profile["daily_cap"] = 1
        with self.assertRaisesRegex(ValueError, "cap"):
            prepare("2")

    def test_header_corruption(self):
        (self.home / "Targets.csv").write_text("Job,Title\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            j.read_table(self.home, "Targets")

    def test_release_checks(self):
        for name in release.FILES:
            release.inspect(name, (j.ROOT / name).read_bytes())
        for name, data in [("private.txt", b"hello"), ("templates/Targets.csv", b"Header\nData"),
                           ("templates/profile.json", json.dumps(self.profile).encode()),
                           ("README.md", b"user@" + b"example.org")]:
            with self.assertRaises(ValueError):
                release.inspect(name, data)


if __name__ == "__main__":
    unittest.main()
