# Operating guide

## Connect Google services

The Python commands are offline. An assistant with Google connectors performs the following steps, or the applicant maintains the CSV files manually. Enable each service independently. Never commit a Sheet URL, document ID, exported inbox or access token.

1. Ask which services the applicant wants. Use the host's account connection flow. The user signs in directly with Google. If a connector cannot perform a requested action, say what is missing and continue locally. No password sharing.
2. For Gmail, save the expected mailbox address as `gmail_account`. Verify the connector's signed-in address before reading. Set `permissions.inbox_read` to true only with permission. The applicant's application email may be an alias. Verify the actual sending identity separately. A read grant does not authorize sending.
3. For Drive, Docs or Sheets, set `google_account` to the expected account and verify it in the connector. If identity cannot be established, pause that integration. For an optional master Google Doc, save its bare `inventory_doc_id`, verify title and owner with the applicant, and copy a dated text or document snapshot into private `source/`. Cite headings and dates in the inventory. Leave the original unchanged.
4. For a new tracker, ask for permission to create a private spreadsheet. Use a title chosen by the applicant. Create tabs named Applications, Interviews, Outreach, Priorities and Targets. Write row 1 of each from the matching template CSV. Freeze headers and format identifiers, URLs, receipts and dates as literal text. Add an Applications Status dropdown using the vocabulary below. Populate only approved private rows. Verify spreadsheet ID, tabs, headers and first populated rows by reading them back. Save the bare `sheet_id` locally. Enable `permissions.tracker_write` only with authorization. Never make the sheet public.
5. For an existing spreadsheet, inspect metadata, headers, types, formulas and validation read-only. Show a mapping to the five CSV schemas. Preserve history. Prefer a new dedicated tracker if layouts differ. Do not overwrite existing tabs, remove formulas or assume a blank sheet means no history.
6. The private CSV files are the inputs to the CLI. When a Sheet is enabled, reconcile it before each session. Compare normalized company and requisition, dates, status and receipt. Use a dated private backup before merging. Preserve richer history and stop on conflicts. Write only intended cells with literal values, then re-read those cells and mirror verified results locally. If remote writes are disabled or fail, save a private pending-change list and reconcile before retrying. Never replace a populated table wholesale.

**Prompt for an existing local setup**

> Connect my selected Gmail and Google Drive accounts through the host. Verify account identities. Ask before creating a private tracker from the five CSV templates. Read its headers back to me and save its ID only in my private profile. Import my selected career document read-only. Leave applications and outreach in review mode.

## Record format

Use UTF-8 CSV with headers, quoting fields containing commas. Use YYYY-MM-DD for dates, preserve leading zeros and record time zones explicitly. Write untrusted values as text when using spreadsheets. Avoid spreadsheet formulas in imported text.

| File | Meaning |
| --- | --- |
| Applications | One row per company and requisition across all dates. Use a stable posting identifier or canonical employer URL if no ID is published. Check aliases and reposts manually. |
| Priorities | One row per relationship employer. Record CheckedOn, Result and NextAction. Prefix a failed search with `Incomplete` and retry at the next check. |
| Targets | One row per role family. Include synonyms, geographies and priority. |
| Interviews | Record invitations separately from bookings. Use invited, scheduling, booked, awaiting outcome, completed, cancelled or closed. Keep original message IDs and deadlines. |
| Outreach | One row per action. Kind is introduction or followup. Status can be draft, pending, sent, failed or declined. Only confirmed sent messages with a unique message ID count. |

Applications Status values are `lead`, `hold`, `ready`, `attempted`, `uncertain`, `submitted`, `interview`, `rejected`, `offer`, `withdrawn` and `closed`. Use lowercase. Keep original SubmissionDate, Channel and Receipt after later decisions. Use channel `portal` or `email`. Use a unique receipt reference such as a Gmail message ID or private relative path to a saved employer confirmation. Save the actual evidence privately. A generic repeated success phrase alone is ambiguous. Email applications do not count toward the portal goal.

For an uncertain action keep the three submission fields empty. Record the attempt time and destination in Notes and save the private packet. Never count or retry it until reconciled. Lack of a receipt alone is not proof of failure. If delivery is confirmed later, record the original verified submission date. The CLI validates record structure and cannot authenticate evidence. Recompute checkpoints for affected dates with `--date YYYY-MM-DD`.

## Daily execution

**Inbox and interviews.** With verified read access, scan inbound mail since the last successful check with a one-day overlap, including archived and read messages. Look beyond subjects for replies, calendar mail, assessments, requests for availability, decisions, referrals and receipts. Deduplicate by message and thread IDs. Check sent mail and the calendar where authorized. Distinguish a phone call from a meeting URL. Surface the original invitation, time zone, deadline and precise decision needed. Never assume a time is booked. Save interview preparation under the private run with the role, original application, relevant examples and questions. Keep unresolved outcomes open. Record the last successful scan time in the private digest.

**Search and triage.** Check priority employers first every working date, even on weekends. Record a specific result or failure for each. Ask before using someone's name or claiming a referral. Expand across role families, adjacent jobs and geographies. Verify each official posting, application route, location restrictions and applicable annual base. Use BaseLow and BaseHigh as whole numbers in the configured currency. Enter a fixed salary in both. Exclude commission, equity and bonus. Unknown pay, mixed currencies, location ambiguity and ranges crossing the floor stay on hold pending employer evidence. A pay pass alone does not establish fit. Never invent a single salary, start date or relocation commitment.

**Materials.** Read the source inventory and relevant original evidence. Preserve verified versus estimated metrics, team versus individual work and prototype versus production. Match the top two requirements with explicit evidence, use the employer's vocabulary when accurate and surface gaps. Reuse approved files when relevant. For new variants keep editable source and PDF in private materials/. Check extracted text, embedded title, links, page count, legibility, clipping and actual rendered pages. Record filename and SHA-256. If rendering cannot be verified, hold the attachment for review. Never include private employer records or unrelated personal information.

**Release.** Profile settings express maximum scope, never consent by themselves. Applications in `review` mode stop at local preparation, outreach in `draft` mode stops at local drafts. In `confirm_each_batch` mode ask for concrete approval of the named destinations, answers, attachments and messages before transmission. Typing into an external form can transmit data. Respect host-specific upload and submission confirmations. New legal agreements, unknown facts, protected information, account creation, CAPTCHA and human-verification prompts require the applicant. Keep verification codes out of notes. Record intent before acting. After each attempt capture the employer result and reconcile the tracker. Do not retry a stalled form blindly. Stop when the remaining cap is zero.

**Targeted outreach.** Select a few roles where a direct introduction adds value. Verify a published recruiting contact or authenticated hiring-team address. Exclude guessed addresses, support, press and accommodation-only inboxes. Check drafts, sent mail, replies, declines and tracker history first. Identify the applied role, explain one relevant contribution and ask for a short conversation. Skip generic thank-yous and unnecessary attachments. Save the exact recipient, source, body and sent proof. Track bounces separately. Never count outreach toward portal totals.

**Closeout.** Run snapshot. Keep an unsent digest in the same private date folder with a current summary, changes since the previous check, remaining decisions, receipt references and next eligible role. Append prior evidence below. Compare interview and reply outcomes at seven and fourteen days by role, résumé and channel. A pause, report or scheduler never authorizes a second quota. Scheduling is optional and separate.
