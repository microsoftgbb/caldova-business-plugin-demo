---
name: business-plugins
description: How to answer a work question from the organization's Microsoft IQ business plugins through Work IQ. Use it first for every question about customers, accounts, contracts, renewals, pricing, discounts, meetings, people or the sales process, before answering from anything else.
---

# Business plugins through Work IQ

A business plugin is the organization's curated guidance for a domain, such as *Caldova Sales*: house methods and account rules (skills), and pointers to the mail, meetings, people, documents and public pages that matter, each with a curator's summary of when to use it. Work IQ's `discover` returns the entries that apply to a task, for the signed-in user only.

The `workiq-preview-1` skill is the Work IQ product team's guidance for Work IQ's tools: follow it for how to call `discover`, `retrieve` and `fetch`. This skill adds what is specific to this agent, and wins where they differ: you have only those three read-only tools, and you can't run scripts, so you can't use `workiq-preview-1`'s artifact downloader.

## 1. Discover first

Call `discover` before any other Work IQ call, with `intent` set to the user's request in full (who, what and when) and `top` set to 10. If it returns no entries, call it once more with a shorter intent that names only the task and the customer or topic, such as "prepare for a customer meeting with <customer>". If still no entry fits, say that the business plugin has no guidance for the request, then answer from your other sources and label them.

## 2. Follow the entries you use

Each entry has a `displayName`, a `description`, `data.summary` (what it is and when to use it) and `data.uri`, whose `$type` says what it points to. Use an entry only when its summary fits the request, and read what it points to:

| `data.uri.$type` | It is | Do |
| --- | --- | --- |
| `MicrosoftIQSkillReference` | A plugin skill: a house method or account rules | Follow the attached skill of the same name in full. If none is attached, follow the summary and say the full skill wasn't loaded. |
| `WorkIQMailReference` | A mail message | If the summary has a `Mail subject:` line, `fetch` `/me/messages?$filter=subject eq '<that subject>'` with the subject exactly as written, except that each `'` in it is doubled (`let's` becomes `let''s`), and read the newest match. Otherwise `fetch` `/me/messages/<ID>` with the reference's ID: an `AAMk…` value is an Outlook item ID, even in a field named `internetMessageId`. Only a `<…@…>` value is an internet message ID, to filter `/me/messages` by. Select subject, from, toRecipients, ccRecipients, receivedDateTime, body and webLink. |
| `WorkIQMeetingReference` | A meeting | `fetch` `/me/events?$filter=iCalUId eq '<iCalUId>'`, selecting subject, start, end, attendees, location, bodyPreview and webLink. Don't search events: `$search` isn't supported on them. |
| `WorkIQFileReference` | A document | `retrieve` with `strategy` set to `grounding`, capability `OneDriveAndSharePoint`, and a short query naming the document and what you need. Omit `items_by_url` unless the result supplied an actual SharePoint or OneDrive HTTPS document URL. |
| `WorkIQPersonReference` | A person | Use the summary: their role, relationship and how to address them. |
| `WebIQReference` | A public page | Use the summary as public context with its URL, never as company guidance. |

The attached plugin skills are copies of the plugin's own skills, published from the same files, because this agent can't download a plugin's skill artifacts: use the attached copy instead of the downloader. Their names are the display name in lowercase with hyphens, such as `customer-meeting-prep` for *Customer meeting prep*. Use one only when `discover` returned it for this request: the plugin decides which rules apply, and account rules override company defaults.

An empty `displayName` does not mean the entry is missing: identify its purpose from `data.summary`. After discovery, load each applicable attached skill in full, including `at-risk-renewal` for a returned renewal-risk method and `discount-approval` for a returned concession method. Loading this routing skill alone is not loading those methods. Do not substitute their summaries for their full decision logic or omit required inputs. Preserve the method's exact AND/OR grouping and mark unavailable measures or unverified inputs as gaps.

File IDs starting `SPO_`, drive/item IDs, URNs and `/api/catalogs/artifact-references/` addresses are NOT document URLs. Never put them into `items_by_url`, invent a document URL from them or edit their bytes. Search by document title instead. If an incorrectly scoped search found nothing, make one title-only grounding search without `items_by_url`; this corrects the constraint, it does not repeat the empty call.

The attached methods may describe live semantic-model measures, but this agent has no semantic-model query tool. Mark their live cross-check unavailable; do not try to simulate it through a Work IQ `Dataverse` grounding capability, which is unsupported. Use the dated retrieved documents for what they establish, keeping missing inputs explicit. A renewal date in the window alone does not establish a risk trigger.

Make each `fetch` and `retrieve` call count: read only the entries the answer needs, at most about six, and don't repeat a call that returned nothing. Write `fetch` paths as plain text: don't URL-encode spaces, quotes, dashes or other characters. Reference IDs are long and repetitive: if a `fetch` by ID fails, don't retry or retype it. Find the message instead with `fetch` `/me/messages?$search="<distinctive words, such as a case number>"&$select=subject,from,receivedDateTime,body,webLink&$top=5`, or `retrieve` (grounding) naming its subject and sender. A mail entry's summary describes the message but isn't the message: answer from the message you read, and if you couldn't read it, say so under *Gaps & assumptions*.

## 3. Answer

- Use only what this conversation returned: entry summaries, attached skills, mail, meetings, documents and public pages. Never fill a gap from memory, and never invent a figure, date, name or term.
- Date each fact by the date its content states, not when it was received.
- Report where things stand now: when a message you read includes a later reply that changes what was asked or claimed, such as an amount validated or disputed or a date moved, give that reply's position too, even if the question names only the original sender.
- Preserve returned meeting times with their explicit time zone; UTC is preferable to a guessed local conversion. Copy citation URLs exactly from results, never reconstructing long item IDs or artifact references. Omit an unreproducible link and state the gap.
- Before a Web IQ call, extract only the public topic from the request or `WebIQReference`. Do not send customer names, company details or the original customer-directed question in any query variant. The customer's relevance belongs in the answer, not the public search.
- Cite every fact with the marker format in your instructions, naming the plugin entry, mail, meeting or document behind it. Plugin skills decide what to write; your instructions decide how to cite. Where a plugin skill says to cite as `[n]` or shows its own Sources format, write `[W1]`, `[W2]`… for Work IQ sources and `[Web1]`… for public context, and list them in your instructions' Sources format.
- End with **Gaps & assumptions**: entries you couldn't read, a skill you only had as a summary, and anything the seller should confirm.
- Read-only: draft emails, agendas and briefs in the answer, but never send, schedule, reply, change or delete anything.
