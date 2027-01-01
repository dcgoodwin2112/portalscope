# 2C · Can a portal URL and a question identify a source?

**Two specific questions found the right source once descriptions were included. Both ambiguous questions still had an irrelevant candidate.** Keep the distinction between a known table, a supplied shortlist and open catalogue search. This exercise gives no reason to launch a new discovery command.

31 December 2026 · Synthetic, offline feasibility only. Fable 5.2 designed the protocol and questions. Opus 5.6 checked the keys and measurement rules independently before execution. A separate Codex session built and ran the temporary probe. Codex independently checked the scores and traffic accounting. Both reviewers interpreted the aggregate outcomes independently. No access to a public portal or real model under evaluation.

## What the test measured

An independent operator had already completed [2A](verify-replay.md), inspected the evidence and chosen follow-ups. The [live view](follow-journey.md) and this lab check could then proceed in parallel.

The selector received a loopback root URL and a question. It knew the two API dialects and tried documented paths. No table, platform label, candidate list or connected tool was provided. This checks selection across a complete small catalogue with known interfaces. It does not test learning arbitrary API routes, inferring user intent or calculating a business answer.

We used the checkout fixtures from `895c29e` with synthetic data. The two listing handlers omitted the deliberately broken extra item and preserved normal or reversed input order. Detail and count handlers were unchanged. Each catalogue held three plausible sources and nine fillers with opaque IDs. All sources within a catalogue had the same row count. The operator controlled all fixture state. The temporary script cannot address external sites through an operator setting.

## Fixed design and scoring

Before scoring, freeze the probe and key. Compare titles alone, titles plus descriptions, and titles plus descriptions with a separate check of tied row counts. Tokenize lowercase ASCII letter and digit runs. Remove `which how did change across from to was the most had in on` and count distinct shared tokens. No stemming. Keep positive scores within one of the top score. No positive score means no match. One selection is confident. Multiple selections signal uncertainty. An exact match requires the entire expected set and nothing else.

Rotate condition order, reverse the catalogue and repeat. Require identical results across order and repeat within each condition. Check at most 30 GETs per execution and no confident wrong selection using descriptions. Treat a missing run as inconclusive. Opus recommended a positive score floor and freezing all filler text. We adopted both before running. We rejected any interpretation of equal counts as an independent effectiveness test.

| Portal | Source labels | Rows per source |
|---|---|---:|
| DKAN | L1 physical loans, L2 combined circulation, L3 branch opening hours | 480 |
| CKAN | B1 tap-on boardings, B2 survey ridership estimates, B3 vehicle kilometres | 3,650 |

| Question | Required | Titles only | With descriptions |
|---|---|---|---|
| Which branch loaned the most physical items in 2023? | L1 | L1, L3 | L1 |
| How did borrowing change across branches from 2021 to 2024? | L1, L2 | None | L1, L2, L3 |
| Which route had the most tap-on boardings in March 2023? | B1 | B1, B3 | B1 |
| Which route was busiest in 2023? | B1, B2 | B1, B3 | B1, B2, B3 |

For this key, borrowing might include digital loans. Busiest refers to passenger demand. A service-distance measure cannot resolve it. These interpretations are authored assumptions. The title-only result for the last question both omitted a valid option and added a distractor.

## Results and cost

- Strict scores were **0/4**, **2/4** and **2/4**. No confident single choice was wrong. This does not give credit for a wrong or overbroad set.
- The 48 executions represent four questions, three conditions, two orders and two repetitions. All order and repeat checks agreed. The tied-count check could not affect the score by design.
- DKAN required 2, 14 and 26 GETs per execution respectively. CKAN required 15, 15 and 27 because its listing needed detail reads even for titles. Across the 48 executions that was 792 requests to synthetic loopback fixtures, including 24 expected CKAN 404 responses to the DKAN path. All other responses were HTTP 200.
- Subjects and platforms were paired. The same author wrote the descriptions and questions. Four cases cannot estimate reliability or rank platforms.

## Decision and recovery

Stop tuning on these items. Before pursuing a general discovery feature, use independently written held-out questions, cross subjects with platforms and vary counts. Score requesting clarification separately from returning too many candidates. Separate selecting a source from answering correctly. The owner must separately authorize any new model trials.

The temporary probe and its synthetic scoring ledger are retained as private research evidence outside the package. No study launcher, special parser or new production dataset was added. The original checkout and fixture hashes are recorded with the ledger. For a local replay, copy the probe to a new private folder and run it from the pinned checkout with its SHA-256 as its only argument. It creates a new sibling JSON file.

| Artifact | SHA-256 |
|---|---|
| Probe | `4d562b3caf857909d2f6963d330958c4fc33efeb000ec891306c561fdd377250` |
| Ledger | `9378403ff0da7ccc98cbb3584a35d2ee32385950f510580df96e705a9be728d1` |
