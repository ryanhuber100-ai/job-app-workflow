"""Build one searchable US Letter resume from plain JSON using Tectonic."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.parse import urlsplit

PREAMBLE = r"""
\documentclass[letterpaper,10pt]{article}
\usepackage[margin=0.6in,top=0.65in]{geometry}
\usepackage{fontspec}
\defaultfontfeatures[\rmfamily]{}
\setmainfont{texgyretermes-regular.otf}[BoldFont=texgyretermes-bold.otf,ItalicFont=texgyretermes-italic.otf,RawFeature={-liga;-clig;-kern}]
\usepackage[hidelinks,pdfstartview={},pdfpagemode=UseNone]{hyperref}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\raggedright\spaceskip=3.12bp
\hyphenpenalty=10000
\exhyphenpenalty=10000
\newcounter{ResumePageCount}
\AddToHook{shipout/after}{\stepcounter{ResumePageCount}}
\AddToHook{enddocument/afterlastpage}{%
  \ifnum\value{ResumePageCount}=1\relax\else
    \PackageError{resume}{Expected exactly one page; got \arabic{ResumePageCount}}{Edit content.}%
  \fi}
\newcommand{\ressection}[1]{\par\vskip 6bp{\fontsize{12bp}{13bp}\selectfont\bfseries #1\par}\vskip 1bp\hrule height .5bp\vskip 3bp}
\newcommand{\resbullet}[1]{\par\vskip 2.6bp{\hangindent=12bp\noindent\makebox[12bp][l]{•}#1\par}}
"""
ESC = {c: "\\" + c for c in "#$%&_{}"}
ESC.update({"\\": r"\textbackslash{}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
            "-": "-{}", "'": r"\char39{}", '"': r"\char34{}", chr(96): r"\char96{}"})


def clean(value):
    if not isinstance(value, str) or not value.strip() or any(ord(c) < 32 for c in value):
        raise ValueError("Use nonempty, single-line text for every resume field.")
    return " ".join(value.split())


def tex(value):
    return "".join(ESC.get(c, c) for c in clean(value))


def metadata(value):
    # Hyperref drops the char command but keeps its numeric argument.
    return "".join(c if c in ("'", '"', chr(96)) else ESC.get(c, c) for c in clean(value))


def generate(data):
    fields = {"name", "headline", "email", "phone", "location", "link", "link_label",
              "title", "blocks", "sources"}
    if not isinstance(data, dict) or set(data) - fields:
        raise ValueError("Unknown resume fields. See the example schema.")
    name, headline, email = (clean(data[k]) for k in ("name", "headline", "email"))
    if not re.fullmatch(r"[A-Za-z0-9._+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", email):
        raise ValueError("Supply a plain email address.")
    title = clean(data.get("title", name + " Resume"))
    expected = [name, headline]
    lines = [PREAMBLE, r"\hypersetup{pdftitle={" + metadata(title) + r"},pdfauthor={" + metadata(name) + "}}",
             r"\begin{document}", r"\fontsize{11bp}{12.95bp}\selectfont",
             r"{\fontsize{22bp}{23bp}\selectfont\bfseries " + tex(name) + r"\par}",
             r"\vskip 2bp{\bfseries " + tex(headline) + r"\par}\vskip 1bp"]
    if data.get("location"):
        expected.append(clean(data["location"]))
        lines.append(tex(data["location"]) + r"\par")
    contact, visible, urls = [], [], []

    def link(url, label):
        urls.append(url)
        visible.append(clean(label))
        contact.append(r"\href{" + url.replace("%", r"\%").replace("#", r"\#") + "}{" + tex(label) + "}")

    if data.get("phone"):
        contact.append(tex(data["phone"]))
        visible.append(clean(data["phone"]))
    link("mailto:" + email, email)
    if data.get("link"):
        url = data["link"]
        if not re.fullmatch(r"https://[A-Za-z0-9./_~?=+&%:#-]+", url) or not urlsplit(url).hostname:
            raise ValueError("Use a public HTTPS profile URL without TeX markup.")
        link(url, data.get("link_label", "Portfolio"))
    expected.append(" | ".join(visible))
    lines.append(" | ".join(contact) + r"\par")
    if not isinstance(data["blocks"], list) or not data["blocks"]:
        raise ValueError("Supply ordered resume blocks.")
    for block in data["blocks"]:
        if not isinstance(block, dict) or set(block) - {"kind", "text", "source"}:
            raise ValueError("Unexpected block format.")
        kind, text = block["kind"], clean(block["text"])
        value = tex(text)
        expected.append(text)
        if kind == "section":
            lines.append(r"\ressection{" + value + "}")
        elif kind == "bullet":
            lines.append(r"\resbullet{" + value + "}")
        elif kind == "employer":
            lines.append(r"\vskip 2bp{\bfseries " + value + r"\par}")
        elif kind == "role":
            lines.append(r"{\itshape " + value + r"\par}")
        elif kind == "skill" and ":" in text:
            label, body = text.split(":", 1)
            lines.append(r"{\bfseries " + tex(label) + ":} " + tex(body) + r"\par")
        elif kind == "text":
            lines.append(value + r"\par")
        else:
            raise ValueError("Unknown block or missing skill label.")
    lines.append(r"\end{document}")
    return "\n".join(lines) + "\n", expected, urls, title


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_tex(folder, cached=False):
    exe = shutil.which("tectonic") or os.getenv("CODEX_TECTONIC_PATH")
    if not exe:
        raise ValueError("Install Tectonic or use a reviewed existing PDF.")
    args = [exe, "--untrusted", "--keep-logs", "-Z", "deterministic-mode"]
    if cached:
        args.append("--only-cached")
    env = dict(os.environ, SOURCE_DATE_EPOCH="1704067200")
    result = subprocess.run(args + ["resume.tex"], cwd=folder, env=env, timeout=240,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (folder / "compiler.txt").write_bytes(result.stdout)
    log = folder / "resume.log"
    if result.returncode or not log.exists() or not (folder / "resume.pdf").is_file():
        raise ValueError("TeX compilation failed. Inspect compiler.txt and resume.log.")
    issues = re.findall(r"Overfull \\[hv]box|Missing character:|Font shape .*undefined", log.read_text(
        encoding="utf-8", errors="replace"))
    if issues:
        raise ValueError("TeX layout or font error: " + issues[0])
    return subprocess.check_output([exe, "--version"], text=True).strip()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build(data, folder, cached=False, filename="Resume.pdf", inventory_hash=None):
    try:
        from resume_qa import check_pdf
    except ImportError as exc:
        raise ValueError("Run python -m pip install -r requirements-latex.txt") from exc
    source, expected, urls, title = generate(data)
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.pdf", filename):
        raise ValueError("Choose a simple PDF basename.")
    if not shutil.which("pdftoppm"):
        raise ValueError("Install Poppler and put pdftoppm on PATH.")
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    work = folder / "build"
    work.mkdir()
    write_json(folder / "content.json", data)
    write_json(folder / "expected.json", expected)
    (work / "resume.tex").write_text(source, encoding="utf-8", newline="\n")
    try:
        version = compile_tex(work, cached)
        pdf = work / "resume.pdf"
        qa = check_pdf(pdf, expected, urls)
        if qa.get("title") != title:
            qa["failures"].append("TITLE_MISMATCH")
        qa.update(passed=not qa["failures"], compiler=version, filename=filename,
                  inventory_sha256=inventory_hash, tex_sha256=digest(work / "resume.tex"),
                  content_sha256=digest(folder / "content.json"))
        write_json(folder / "qa.json", qa)
        if not qa["passed"]:
            raise ValueError("PDF held for correction: " + ", ".join(qa["failures"]))
        subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "145", str(pdf),
                        str(folder / "preview")], check=True, timeout=60)
    except subprocess.SubprocessError as exc:
        raise ValueError("Compilation or rendering failed. Inspect the build folder.") from exc
    if not (folder / "preview.png").stat().st_size or digest(pdf) != qa["pdf_hash"]:
        raise ValueError("Missing preview or PDF changed after validation.")
    pdf.rename(folder / filename)
    return folder / filename
