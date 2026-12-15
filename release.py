"""Export only reviewed Git blobs. Never walk the user's filesystem for artifacts."""
import csv
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FILES = {
    "resume_latex.py", "resume_qa.py", "requirements-latex.txt", "test_latex.py", "templates/resume.example.json",
    ".gitignore", ".gitattributes", ".github/workflows/check.yml",
    "README.md", "AGENTS.md", "WORKFLOW.md", "jobhunt.py", "test_jobhunt.py", "release.py",
    "templates/inventory.md", "templates/profile.json", "templates/packet.md",
    "templates/Applications.csv", "templates/Interviews.csv", "templates/Outreach.csv",
    "templates/Targets.csv", "templates/Priorities.csv",
}
PATTERNS = [
    r"(?i)[\w.+-]+@(?!example\.invalid\b)[\w.-]+\.[a-z]{2,}",
    r"(?i)(?:[a-z]:[\\/]+users[\\/]|/(?:home|users)/)[^/\s]+",
    r"(?i)docs\.google\.com/(?:spreadsheets|document)/d/[\w-]+",
    r"(?i)(?:gh[pousr]_|github_pat_|ya29\.|AIza|sk-)[\w-]{15,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"(?<!\d)\d{3}[-. ]\d{3}[-. ]\d{4}(?!\d)",
]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def inspect(name, blob):
    if name not in FILES:
        raise ValueError(f"Unexpected path: {name}")
    text = blob.decode("utf-8")
    if "\x00" in text or any(re.search(pattern, text) for pattern in PATTERNS):
        raise ValueError(f"Review possible private content in {name}")
    if name.endswith(".csv") and len(list(csv.reader(text.splitlines()))) != 1:
        raise ValueError(f"Only headers allowed in {name}")
    if name == "templates/profile.json":
        p = json.loads(text)
        defaults = dict(time_zone="local", currency="USD", minimum_base=None, daily_cap=5,
                        permissions=dict(inbox_read=False, tracker_write=False,
                                         applications="review", outreach="draft"))
        for key in ("name", "email", "phone", "location", "portfolio", "work_authorization",
                    "sponsorship", "travel", "availability", "preferences", "gmail_account",
                    "google_account", "sheet_id", "inventory_doc_id"):
            defaults[key] = ""
        defaults["locations"] = []
        if p != defaults:
            raise ValueError("Profile must have blank identities and safe initial permissions.")


def export():
    if Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve() != ROOT:
        raise ValueError("Run inside the standalone starter Git repository.")
    if git("status", "--porcelain"):
        raise ValueError("Review and commit public changes first.")
    commit = git("rev-parse", "HEAD").decode().strip()
    entries = git("ls-tree", "-rz", commit).decode().rstrip("\0").split("\0")
    blobs = {}
    for item in entries:
        meta, path = item.split("\t", 1)
        mode, kind, sha = meta.split()
        if kind != "blob" or mode != "100644" or path not in FILES:
            raise ValueError(f"Unexpected file, link or mode: {path}")
        content = git("cat-file", "blob", sha)
        inspect(path, content)
        blobs[path] = content
    if set(blobs) != FILES:
        raise ValueError(f"Missing files: {sorted(FILES - set(blobs))}")
    target = ROOT.parent / f"job-search-starter-{commit[:10]}.zip"
    with zipfile.ZipFile(target, "x") as archive:
        for name in sorted(blobs):
            info = zipfile.ZipInfo("job-search-starter/" + name)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, blobs[name], compress_type=zipfile.ZIP_DEFLATED)
    print(target)


if __name__ == "__main__":
    try:
        export()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Release blocked: {exc}")
