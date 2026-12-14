# Job Search Starter

Run an applicant-owned job search with a coding assistant, a private folder and a small Python helper. The assistant handles conversations, research, résumé review and connected apps. Python checks local inputs, catches duplicate records and produces dated checkpoints. No server or API keys are needed.

**Start in an independent clone.** Open just this repository in your assistant. Keep your private folder outside Git. A GitHub fork or a copy of the release ZIP contains only the workflow and blank templates.

## Try it without an account

Use Python 3.10 or newer. On some systems use `python3` or `py` in place of `python`.

```sh
python jobhunt.py demo
```

The temporary demo shows one confirmed submission, an uncertain attempt, an eligible role and a pay range that needs clarification. It never reads your home workspace or contacts an employer.

## Set up your search

**With an assistant**, open this repository and paste the following.

> Read AGENTS.md and WORKFLOW.md. Onboard me in a new private workspace. Ask for my résumé, career evidence, target roles, locations, pay constraints and any priority employers. Offer local CSV or a new private Google Sheet. Help me connect and verify only the accounts I select. Show me the facts you extracted, flag gaps and run a review-only first pass. Do not submit, send, schedule or share anything.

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

The helper runs locally. It does not authenticate to Google, synchronize in the background, invoke a model, operate browsers, generate a PDF, or schedule jobs. Those steps require a capable assistant or manual action. No historical approvals, tracker rows, scheduled tasks or application history are bundled.

## Prepare one application

Add a row in the private Applications.csv using the [record format](WORKFLOW.md#record-format). For a verified role, set Status to `ready` and include its official URL, location, annual base, currency and pay source. Save a tailored PDF under the private materials folder. Substitute the actual values below.

```sh
python jobhunt.py packet --company "Example Co" --req "123" --resume "Resume.pdf"
```

This creates a new private review checklist and JSON manifest with the exact job record, inventory hash and résumé hash. It checks the PDF header, not visual quality. Inspect the rendered document and verify that the attachment still matches the hash before release. Keep the daily tracker up to date after each action.

## Maintain or share

Run `python -m unittest -v` and `python release.py` from a clean commit. The release builder checks a fixed list of paths, blank templates and common leakage patterns, then exports only the reviewed commit's approved files to a ZIP beside the repository. Review the contents before sharing. The check cannot find every kind of personal information.

For a new GitHub repository, create an empty repository in your own account. Review `git log --all --oneline` and `git ls-files` first. In the starter directory only, use `git remote add origin YOUR_REPOSITORY_URL` followed by `git push -u origin main`. To share a customized version with no earlier history, unpack a reviewed release into an empty directory and initialize a fresh repository there. A push includes reachable history, including files deleted in later commits.

The starter has no chosen redistribution license. Choose terms you own and are comfortable granting before public distribution.
