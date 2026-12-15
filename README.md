# Job Application Workflow

Turn your résumé and job preferences into a private job search workspace. A coding assistant walks you through setup, helps tailor applications and keeps track of interviews. A small Python helper checks for duplicates, flags salary gaps and counts confirmed submissions.

## Start here · copy this into Codex

Open a **local** Codex session in an empty folder, or use another assistant that can read files and run commands on your computer. Paste the whole prompt below. If you already opened this project, the same prompt works there.

```text
Help me set up my own job search using https://github.com/ryanhuber100-ai/job-app-workflow

If this project is already open, use it. Otherwise clone it into a new
folder and work from there. Read README.md, AGENTS.md and WORKFLOW.md.
Follow the guided onboarding in AGENTS.md, one short step at a time.
Start with the demo, then help me build a private workspace outside Git.
Ask what roles I want, review my résumé with me and offer optional
Google connections. Finish with a review-only checkpoint and show me
where everything lives. Do not submit applications or send messages.
```

**Have ready** a résumé or career notes, an idea of the jobs and locations you want, and your minimum annual base pay. You can start with local files and connect Google later. Core commands use Python 3.10+ and its standard library. [Building a résumé](#build-a-résumé-with-latex) adds LaTeX and PDF tools.

**Keep your details private.** Give the assistant a path to your résumé on your computer. Never upload it to this public repository, paste it into an issue or put credentials in the templates. Your working files live in a separate folder, usually `~/.jobhunt`.

### If your assistant cannot clone the project

[Download the ZIP](https://github.com/ryanhuber100-ai/job-app-workflow/archive/refs/heads/main.zip), extract it, and open the folder containing `jobhunt.py` in your assistant. Paste the prompt above. You can also use these terminal commands.

```sh
git clone https://github.com/ryanhuber100-ai/job-app-workflow.git
cd job-app-workflow
python jobhunt.py demo
```

### What the walkthrough covers

1. **Try a fictional search.** See a confirmed application, a submission that needs verification and a role with uncertain pay.
2. **Create your private workspace.** Choose your targets, pay floor, currency, travel preferences and daily limit. Review the facts extracted from your documents.
3. **Choose a tracker.** Local CSV works immediately. With compatible connectors, your assistant can help create a private Google Sheet, read a selected Google Doc and check Gmail for employer replies. [Google setup and permissions](WORKFLOW.md#connect-google-services)
4. **Run the first checkpoint.** See your target roles, priority employers and next steps. A new search should show zero submissions. Already applying? Reconcile your existing records before starting.

Once setup is complete, skip to [your daily prompt](#run-a-day). If you prefer doing setup yourself, follow the steps below.

## Try it without an account

Use Python 3.10 or newer. On some systems use `python3` or `py` in place of `python`.

```sh
python jobhunt.py demo
```

The temporary demo shows one confirmed submission, an uncertain attempt, an eligible role and a pay range that needs clarification. It never reads your home workspace or contacts an employer.

## Manual setup

**From a terminal**, have a résumé or career notes ready and run the wizard.

```sh
python jobhunt.py setup
```

The wizard copies one document into your private folder and fills the basic profile and first role family. Alternatively, `python jobhunt.py init` creates blank files for manual or assistant-led setup. Pick one. Neither command replaces an existing folder.

1. Review `profile.json`. Set the annual base floor, currency, acceptable locations, daily cap and any confirmed answers. The floor starts unset. Use whole annual units. Leave unknowns empty. The computer's local date is the default. For a different region use an IANA time zone and install `tzdata` if your Python lacks zone data.
2. Put any further evidence in `source/`. Replace `inventory.md` with verified experience and source references. Ask the assistant to interview you about missing facts. A Google Doc can supply the evidence through a connected assistant.
3. Add role families to `Targets.csv` and optional referral employers to `Priorities.csv`. Keep column names unchanged.
4. Follow [the Google setup](WORKFLOW.md#connect-google-services) if desired. Run the commands below.

```sh
python jobhunt.py doctor
python jobhunt.py checkpoint
python jobhunt.py snapshot
```

Default workspace is `~/.jobhunt` in your user account. Use `--home PATH` on each command or set `JOBHUNT_HOME` to select a different private folder. Use a separate folder for each applicant. Grant your assistant access only to the chosen workspace if prompted. Keep private backups. Files are ordinary local plaintext, including contact data and evidence. Use a protected device and avoid shared folders.

## Run a day

> Read AGENTS.md. Reconcile my inbox and tracker if enabled, report interviews and decisions, check priority employers, then find plausible openings. Prepare the first three with evidence and show me what needs my approval. Save a checkpoint.

Review is the default. To allow requests for actual submissions, choose `confirm_each_batch` for applications in the private profile. Outreach has its own setting. Review the recipients, claims, documents, consent and destination for each batch. You control the cap and can stop earlier. See [the operating guide](WORKFLOW.md) for statuses, interview handling, quality checks and connector boundaries.

The helper runs locally. It does not authenticate to Google, synchronize in the background, invoke a model, operate browsers or schedule jobs. Those steps require a capable assistant or manual action. No historical approvals, tracker rows, scheduled tasks or application history are bundled.

## Build a résumé with LaTeX

Ask your assistant to walk you through this once. The default for new PDFs is [Tectonic](https://tectonic-typesetting.github.io/) with Poppler. You can still reuse a reviewed PDF or export from Word if needed.

1. Install Tectonic and Poppler for your OS. Put `tectonic` and `pdftoppm` on PATH. Use a Python virtual environment for the PDF checks.
2. Run these commands from the checkout. The last one builds a fictional résumé in a temporary workspace. The first build may download TeX packages and fonts. After the cache is warm, use `--cached` on résumé builds for offline operation.

```sh
tectonic --version
pdftoppm -v
python -m pip install -r requirements-latex.txt
python -c "import os, unittest; os.environ['LATEX_TEST']='1'; unittest.main(module='test_latex')"
```

3. After `doctor` passes, ask the assistant to create `resume.json` **inside the private workspace** from your reviewed inventory and a target posting. Use [the fictional example](templates/resume.example.json) for structure only. Replace every example claim. Each block needs a kind, plain text and a private source locator such as an inventory heading and paragraph number. Section headings need no locator. Use a colon between a skill label and its details. The helper takes name, location, phone, email and optional HTTPS portfolio directly from your private profile. Set `link_label` in the draft for a custom portfolio label. Only include contact details you want employers to see.
4. Choose a fresh revision name for each attempt. Add the same `--home` you used for setup if you changed the default.

```sh
python jobhunt.py resume --variant analyst-v1
```

5. Open `materials/analyst-v1/preview.png` and `Resume.pdf` in that private revision. Check all wording, links, reading order and layout against the posting and your evidence. Only the PDF goes to employers. The JSON, generated TeX, expected text, build logs, preview and QA report stay private.

The builder requires one searchable US Letter page with legible type, the expected title, text and links, and no large empty areas. Failed checks leave diagnostics in the revision. For overflow, cut lower-priority detail. For underfill, add relevant verified evidence if available. Use a separately reviewed PDF if the layout does not suit your career history. Identical inputs produced identical PDF bytes in repeated tests with the same compiler and cache. Recheck after tool or font changes.

## Prepare one application

Add a row in the private Applications.csv using the [record format](WORKFLOW.md#record-format). For a verified role, set Status to `ready` and include its official URL, location, annual base, currency and pay source. Use the reviewed revision above. For a separately checked external PDF, put it directly under private materials/ and pass its filename. Substitute the actual values below.

```sh
python jobhunt.py packet --company "Example Co" --req "123" --resume "analyst-v1/Resume.pdf"
```

This creates a new private review checklist and JSON manifest with the exact job record, inventory hash and résumé hash. Generated revisions must match the passing QA report and current inventory hash. A standalone fallback file gets only a PDF header check. Inspect the rendered document and verify that the attachment still matches the hash before release. Keep the daily tracker up to date after each action.

## Maintain or share

Run `python -m unittest -v` and `python release.py` from a clean commit. The release builder checks a fixed list of paths, blank templates and common leakage patterns, then exports only the reviewed commit's approved files to a ZIP beside the repository. Review the contents before sharing. The check cannot find every kind of personal information.

You can use the workflow locally without pushing any changes. To update a clean clone, run `git pull --ff-only` from the project folder. Your private workspace stays separate. Review template changes before updating existing private files. Never rerun setup over an existing workspace.

The starter has no chosen redistribution license. Choose terms you own and are comfortable granting before public distribution.
