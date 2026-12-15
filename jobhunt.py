"""Offline helper for an applicant-owned, agent-assisted job search."""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
TABLES = ("Applications", "Interviews", "Outreach", "Priorities", "Targets")
APP_STATES = {"lead", "hold", "ready", "attempted", "uncertain", "submitted",
              "interview", "rejected", "offer", "withdrawn", "closed"}
SAMPLE = "Fictional Applicant"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def private_path(path):
    home = Path(path).expanduser().resolve()
    require(not home.is_relative_to(ROOT), "Choose a private directory outside the starter repository.")
    for parent in (home, *home.parents):
        require(not (parent / ".git").exists(), "Keep applicant data outside Git working trees.")
    return home


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def init(home):
    require(not home.exists(), "Workspace already exists. Nothing overwritten.")
    home.mkdir(mode=0o700, parents=True)
    for name in ("source", "materials", "runs"):
        (home / name).mkdir()
    for name in ["profile.json", "inventory.md", *[t + ".csv" for t in TABLES]]:
        shutil.copyfile(TEMPLATES / name, home / name)
    (home / ".gitignore").write_text("*\n", encoding="utf-8")


def setup(home, ask=input):
    """Gather basic inputs before creating a workspace. No network or credentials."""
    require(not home.exists(), "Workspace exists. Edit its profile.json directly.")

    def prompt(label, default=""):
        answer = ask(label + (f" [{default}]" if default else "") + ": ").strip() or default
        require(answer, f"{label} is required.")
        return answer

    name = prompt("Name")
    email = prompt("Application email")
    require(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email), "Invalid email.")
    city = prompt("Current city or region")
    locations = [s.strip() for s in prompt("Acceptable locations, separated by |").split("|")]
    require(all(locations), "Enter one or more locations.")
    currency = prompt("Currency", "USD").upper()
    require(re.fullmatch("[A-Z]{3}", currency), "Enter a three-letter currency.")
    floor = int(prompt("Minimum annual base, whole units"))
    cap = int(prompt("Daily application cap", "5"))
    require(floor >= 0 and cap > 0, "Invalid floor or cap.")
    family = prompt("First role family")
    terms = prompt("Search terms")
    source = Path(prompt("Path to existing resume or career notes").strip('"')).expanduser()
    require(source.is_file() and source.suffix.lower() in (".pdf", ".docx", ".txt", ".md"),
            "Choose a PDF, DOCX, TXT or Markdown file.")
    init(home)
    p = json.loads((home / "profile.json").read_text(encoding="utf-8"))
    p.update(name=name, email=email, location=city, locations=locations,
             currency=currency, minimum_base=floor, daily_cap=cap)
    save_json(home / "profile.json", p)
    shutil.copyfile(source, home / "source" / source.name)
    append(home, "Targets", [family, terms, " | ".join(locations), "1", ""])
    print(f"Created {home}. Review inventory.md with your assistant before running doctor.")


def load_profile(home):
    p = json.loads((home / "profile.json").read_text(encoding="utf-8-sig"))
    require(isinstance(p, dict), "Expected an object in profile.json")
    schema = json.loads((TEMPLATES / "profile.json").read_text(encoding="utf-8"))
    for k, v in schema.items():
        require(k in p and (v is None or type(p[k]) is type(v)), f"Missing or invalid profile field: {k}")
    require(p["name"].strip() and re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", p["email"]),
            "Set your name and email in profile.json.")
    require(p["location"].strip() and p["locations"] and all(isinstance(s, str) and s.strip()
            for s in p["locations"]), "Set location and acceptable locations.")
    require(p["daily_cap"] > 0, "daily_cap must be a positive integer.")
    require(type(p["minimum_base"]) is int and p["minimum_base"] >= 0,
            "Choose minimum_base in whole annual units. Use 0 only deliberately.")
    require(re.fullmatch("[A-Z]{3}", p["currency"]), "Use an uppercase three-letter currency code.")
    perms = p["permissions"]
    require(set(perms) == set(schema["permissions"]) and
            all(type(perms[k]) is bool for k in ("inbox_read", "tracker_write")) and
            perms["applications"] in ("review", "confirm_each_batch") and
            perms["outreach"] in ("draft", "confirm_each_batch"), "Check permissions against the template.")
    for field in ("gmail_account", "google_account"):
        if p[field]:
            require(re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", p[field]), f"Invalid {field}")
    for field in ("sheet_id", "inventory_doc_id"):
        if p[field]:
            require(p["google_account"] and re.fullmatch(r"[A-Za-z0-9_-]+", p[field]),
                    f"Set google_account and use the bare ID for {field}.")
    require(not perms["inbox_read"] or p["gmail_account"], "Set gmail_account before enabling inbox reads.")
    require(not perms["tracker_write"] or p["sheet_id"], "Set sheet_id before enabling writes.")
    return p


def today(p):
    zone = p["time_zone"]
    return date.today() if zone == "local" else datetime.now(ZoneInfo(zone)).date()


def read_table(home, name):
    header = (TEMPLATES / (name + ".csv")).read_text(encoding="utf-8").strip().split(",")
    with (home / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        require(reader.fieldnames == header, f"Unexpected headers in {name}.csv. Check templates.")
        rows = []
        for r in reader:
            require(None not in r and None not in r.values(), f"{name} line {reader.line_num}: check column count.")
            if any(s.strip() for s in r.values()):
                rows.append({k: v.strip() for k, v in r.items()})
    return rows


def append(home, name, values):
    with (home / (name + ".csv")).open("a", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerow(values)


def key(row):
    return tuple(" ".join(row[k].casefold().split()) for k in ("Company", "Requisition"))


def pay(p, row):
    low, high = row["BaseLow"], row["BaseHigh"]
    if row["Currency"] != p["currency"] or not low or not row["PaySource"] or not row["Location"]:
        return "verify local base"
    require(low.isdecimal() and (not high or high.isdecimal() and int(high) >= int(low)),
            f"Bad annual base range for {key(row)}")
    if int(low) < p["minimum_base"]:
        return "below floor" if high and int(high) < p["minimum_base"] else "verify minimum"
    return "eligible pay"


def valid_destination(url):
    parts = urlsplit(url)
    return parts.scheme == "https" and bool(parts.hostname) and parts.username is None


def audit(home, p, day):
    data = {name: read_table(home, name) for name in TABLES}
    seen, receipts, attempts, queue = set(), set(), [], []
    portals, emailed, outreach, followups = [], 0, 0, 0
    for a in data["Applications"]:
        k = key(a)
        require(all(k) and a["Role"] and k not in seen, f"Missing identity or duplicate application: {k}")
        seen.add(k)
        state = a["Status"].lower()
        require(state in APP_STATES, f"Unknown status for {k}: {state}")
        submitted = (a["SubmissionDate"], a["Channel"], a["Receipt"])
        if any(submitted) or state == "submitted":
            require(all(submitted) and a["Channel"] in ("portal", "email") and
                    state not in ("lead", "ready", "attempted", "uncertain", "hold"),
                    f"Reconcile the status, submission date, channel and receipt for {k}")
            require(a["Receipt"] not in receipts, f"Reused receipt reference for {k}")
            receipts.add(a["Receipt"])
            if date.fromisoformat(a["SubmissionDate"]) == day:
                if a["Channel"] == "portal":
                    portals.append(a)
                else:
                    emailed += 1
        if state in ("attempted", "uncertain"):
            attempts.append(a)
        if state in ("lead", "hold", "ready"):
            rating = pay(p, a)
            if state == "ready":
                require(rating == "eligible pay" and valid_destination(a["URL"]),
                        f"Cannot mark {k} ready. Check the official URL, local base and source.")
            queue.append((a, rating))
    sent = set()
    for r in data["Outreach"]:
        if r["Status"].lower() == "sent":
            require(r["Recipient"] and r["Source"] and r["MessageID"] and r["MessageID"] not in sent
                    and r["Kind"] in ("introduction", "followup"), "Check outreach recipient, source, kind and sent ID.")
            sent.add(r["MessageID"])
            if date.fromisoformat(r["SentDate"]) == day:
                outreach += r["Kind"] == "introduction"
                followups += r["Kind"] == "followup"
    pending = [r for r in data["Priorities"] if r["CheckedOn"] != day.isoformat()
               or not r["Result"] or r["Result"].lower().startswith("incomplete")]
    interviews = [r for r in data["Interviews"] if r["Status"].lower() not in ("closed", "completed", "cancelled")]
    return data, portals, emailed, outreach, followups, pending, interviews, attempts, queue


def check(home, p, day):
    inventory = home / "inventory.md"
    require(inventory.read_text(encoding="utf-8-sig").strip() and
            inventory.read_bytes() != (TEMPLATES / "inventory.md").read_bytes(),
            "Replace the inventory guide with verified career evidence.")
    data = audit(home, p, day)[0]
    require(any(r["RoleFamily"] and r["SearchTerms"] for r in data["Targets"]),
            "Add at least one role family and search terms to Targets.csv.")
    require(any(f.is_file() and f.suffix.lower() in (".pdf", ".txt", ".docx", ".md")
                for f in (home / "source").iterdir()), "Place your original résumé or source notes in source/.")
    return hashlib.sha256(inventory.read_bytes()).hexdigest()


def report(home, p, day):
    digest = check(home, p, day)
    data, portals, emails, intros, followups, pending, interviews, attempts, queue = audit(home, p, day)
    remaining = max(0, p["daily_cap"] - len(portals))
    lines = [f"# Search checkpoint · {day}", "",
             f"Portal receipts {len(portals)}/{p['daily_cap']} · Remaining {remaining}",
             f"Email applications {emails} · Introductions {intros} · Follow-ups {followups}",
             "", "## First actions"]
    if not remaining:
        lines.append("- Daily cap reached. Stop portal submissions.")
    if p["permissions"]["inbox_read"]:
        lines.append("- Verify the connected inbox and reconcile new mail before acting.")
    else:
        lines.append("- Inbox access off. Reconcile any manually supplied updates.")
    for r in interviews:
        lines.append(f"- {r['Company']} · {r['Status']} · {r['When']} {r['TimeZone']} · {r['NextAction']}")
    for r in attempts:
        lines.append(f"- Reconcile before retry · {r['Company']} · {r['Requisition']}")
    for r in pending:
        lines.append(f"- Check priority employer · {r['Company']} · {r['NextAction']}")
    lines.extend(["", "## Queue"])
    for r, rating in queue:
        lines.append(f"- {r['Company']} · {r['Role']} · {r['Status']} · {rating} · {r['NextAction']}")
    lines.extend(["", "## Recorded portal receipts"])
    lines.extend(f"- {r['Company']} · {r['Role']} · {r['Requisition']}" for r in portals)
    lines.extend(["", "## Targets"])
    lines.extend(f"- {r['RoleFamily']} · {r['SearchTerms']}" for r in data["Targets"])
    lines.extend(["", f"Inventory SHA-256 · {digest}", "Local records only. Verify external evidence separately."])
    return "\n".join(lines) + "\n"


def snapshot(home, day, text):
    folder = home / "runs" / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%H%M%S-%f")
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder,
                                     prefix=f"checkpoint-{stamp}-", suffix=".md", delete=False) as f:
        f.write(text)
    return Path(f.name)


def resume_build(home, p, day, content, variant, cached):
    from resume_latex import build
    fingerprint = check(home, p, day)
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", variant), "Use a simple revision name.")
    src = (home / content).resolve()
    require(src.is_relative_to(home) and src.suffix == ".json", "Use a private JSON draft.")
    materials = home / "materials"
    require(materials.resolve() == materials, "Use a local private materials directory.")
    data = json.loads(src.read_text(encoding="utf-8-sig"))
    require(isinstance(data, dict) and not set(data) - {"headline", "blocks", "link_label"},
            "Use headline, blocks and optional link_label. Contact details come from profile.json.")
    require(isinstance(data.get("blocks"), list) and all(
        isinstance(b, dict) and "kind" in b and "text" in b and
        (b["kind"] == "section" or isinstance(b.get("source"), str) and b["source"].strip())
        for b in data["blocks"]), "Provide kind, text and a source reference for each claim.")
    require("headline" in data, "Supply a headline.")
    data.update(name=p["name"], email=p["email"], location=p["location"],
                phone=p.get("phone"), link=p.get("portfolio"))
    return build(data, materials / variant, cached, inventory_hash=fingerprint)


def packet(home, p, day, company, req, resume):
    """Create a private draft only. No tracker edits or external actions."""
    inventory_hash = check(home, p, day)
    data, portals, *_ = audit(home, p, day)
    require(len(portals) < p["daily_cap"], "Daily cap reached.")
    target = key({"Company": company, "Requisition": req})
    row = next((r for r in data["Applications"] if key(r) == target), None)
    require(row and row["Status"].lower() == "ready", "Select one ready row by company and requisition.")
    pdf = (home / "materials" / resume).resolve()
    require(pdf.is_relative_to(home / "materials") and pdf.suffix.lower() == ".pdf" and pdf.is_file(),
            "Choose an existing PDF under the private materials folder.")
    content = pdf.read_bytes()
    require(content.startswith(b"%PDF-"), "File is missing a PDF header.")
    digest = hashlib.sha256(content).hexdigest()
    if pdf.parent != home / "materials":
        qa = json.loads((pdf.parent / "qa.json").read_text(encoding="utf-8"))
        require(qa.get("passed") is True and qa.get("filename") == pdf.name and
                qa.get("pdf_hash") == digest and qa.get("inventory_sha256") == inventory_hash,
                "Generated PDF or evidence changed. Rebuild and review the new revision.")
    folder = home / "runs" / day.isoformat()
    folder.mkdir(parents=True, exist_ok=True)
    dest = Path(tempfile.mkdtemp(prefix="packet-", dir=folder))
    manifest = dict(date=str(day), application=row, resume=pdf.name, resume_sha256=digest,
                    inventory_sha256=inventory_hash, review="pending")
    save_json(dest / "manifest.json", manifest)
    template = (TEMPLATES / "packet.md").read_text(encoding="utf-8")
    details = [f"# {row['Company']} · {row['Role']}", "", "Draft only. Pending human review.", "",
               f"- Requisition {row['Requisition']} · {row['URL']}", f"- Location {row['Location']}",
               f"- Annual base minimum {row['Currency']} {row['BaseLow']} · {row['PaySource']}",
               f"- Attachment {pdf.name} · SHA-256 {digest}", "", template]
    (dest / "review.md").write_text("\n".join(details), encoding="utf-8")
    return dest


def demo(home):
    init(home)
    p = json.loads((home / "profile.json").read_text(encoding="utf-8"))
    p.update(name=SAMPLE, email="applicant@example.invalid", location="Example City",
             locations=["Remote"], daily_cap=3, minimum_base=60000)
    save_json(home / "profile.json", p)
    (home / "inventory.md").write_text("Fictional example. Built an order dashboard.", encoding="utf-8")
    (home / "source" / "notes.txt").write_text("Fictional order dashboard.", encoding="utf-8")
    append(home, "Targets", ["Reporting", "data analyst", "Remote", "1", ""])
    append(home, "Priorities", ["Example Studio", "", "Ask before applying", "", "", "Verify openings"])
    for n, status in enumerate(["submitted", "uncertain", "ready", "lead"]):
        proof = [str(today(p)), "portal", "example-receipt"] if not n else [""] * 3
        append(home, "Applications", ["Example Co", str(n), "Analyst", "https://example.invalid",
               "Remote", "USD", "50000" if n == 3 else "65000", "80000", "Sample listing", status,
               *proof, "", ""])
    return report(home, p, today(p))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init", "setup", "doctor", "checkpoint", "snapshot", "demo", "packet", "resume"])
    parser.add_argument("--content", default="resume.json", help="Draft relative to the private workspace")
    parser.add_argument("--variant", help="New directory name under materials")
    parser.add_argument("--cached", action="store_true", help="Use only cached Tectonic packages")
    parser.add_argument("--company")
    parser.add_argument("--req")
    parser.add_argument("--resume", help="PDF filename under the private materials folder")
    parser.add_argument("--home", type=Path, default=Path(os.getenv("JOBHUNT_HOME", "~/.jobhunt")))
    parser.add_argument("--date", type=date.fromisoformat)
    args = parser.parse_args()
    if args.command == "demo":
        with tempfile.TemporaryDirectory() as folder:
            print(demo(Path(folder) / "sample"))
        return
    home = private_path(args.home)
    if args.command == "setup":
        setup(home)
        return
    if args.command == "init":
        init(home)
        print(f"Created {home}. Follow README.md or ask your assistant to onboard you.")
        return
    p = load_profile(home)
    day = args.date or today(p)
    if args.command == "resume":
        if not args.variant:
            parser.error("resume requires --variant")
        print(resume_build(home, p, day, args.content, args.variant, args.cached))
        print("Review all facts and the exact preview.png before using the PDF.")
    elif args.command == "packet":
        if not all((args.company, args.req, args.resume)):
            parser.error("packet requires --company, --req and --resume")
        print(packet(home, p, day, args.company, args.req, args.resume))
    elif args.command == "doctor":
        check(home, p, day)
        print("Local inputs passed structural checks. No account, claim or receipt was verified online.")
        print("Gmail:", "configured" if p["gmail_account"] else "off",
              "| Sheets:", "configured" if p["sheet_id"] else "local CSV")
    else:
        text = report(home, p, day)
        print(text)
        if args.command == "snapshot":
            print("Saved", snapshot(home, day, text))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        main()
    except ZoneInfoNotFoundError:
        sys.exit("Unknown time zone. Use local, install tzdata or pass --date YYYY-MM-DD.")
    except (OSError, ValueError, csv.Error) as exc:
        sys.exit(f"Cannot proceed: {exc}")
