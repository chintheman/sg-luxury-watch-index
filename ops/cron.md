# Scheduled pipeline — cron as code

Zo automations live in Zo's own scheduler, not in this repo, and there is no
API to export them. This file is the authoritative record: if the automation
is lost or altered, restore it from here.

## Automation

| Field | Value |
|---|---|
| id | `ae2776ca-440f-4ef6-bf32-1af550a66acd` |
| title | Run SG Luxury Watch Index Incremental Scraper |
| schedule | `DTSTART;TZID=Asia/Singapore:20260621T160906` / `RRULE:FREQ=DAILY;BYHOUR=12,18` |
| timezone | Asia/Singapore (12:00 and 18:00 SGT) |
| delivery | Telegram — group "(Project) Luxury Watch Index" |
| active | yes |

## Instruction (current — one command)

```
Run the SG Luxury Watch Index pipeline:

1. cd /home/workspace/projects/sg-luxury-watch-index && python3 pipeline.py > /tmp/sg-lwix-run.log 2>&1; echo "PIPELINE_EXIT=$?"; cat /tmp/sg-lwix-run.log

2. Upload the refreshed index as a space asset:
   update_space_asset with
     source_file: /home/workspace/projects/sg-luxury-watch-index/data/index.json
     asset_path:  /data/watch-index.json

Report to the Telegram group "(Project) Luxury Watch Index":
- Current SG-LWIX value and day-over-day change
- Listings exported, and how many were dropped (expired / sold / dead links)
- Any line under "Anomalies flagged for review" — quote these verbatim
- Any channel reporting zero new messages

Delivery: read `hermes send --list telegram` first. The group has been
unreachable from both bots since 2026-08-10 (see the Telegram section below),
and an attempted-and-failed group send burns the per-turn limit on the DM
fallback — so if the group is not listed, skip it and send the report to the
user's DM.
```


## Runner note — capture stdout to a file (2026-10-14)

UPDATED 2026-10-15: applied. Step 1 of the automation now redirects to
`/tmp/sg-lwix-run.log` and cats it, so the run's stdout survives even if the
agent's own command framing loses it. Motivating incident: on the 2026-10-15
12:00 run the agent piped `pipeline.py` through `tail -60` and threw away the
scrape and export sections, forcing a re-derivation of the round's counts.

A full pipeline run takes ~6.5 minutes. On the 2026-10-14 18:00 run the bash
tool call returned `incomplete` partway through while the process kept running
to completion, so the harness stopped collecting stdout and the run's own
numbers had to be re-derived from the DB afterwards. Redirect future runs:

```
python3 pipeline.py > /tmp/sg-lwix-run.log 2>&1
```

so the output survives regardless of what the tool layer does with the call.

## Why this replaced the previous instruction

The automation used to invoke the three scripts by hand:

```
python3 scraper/scraper.py
python3 index/export_pipeline.py
python3 index/index_engine.py
```

That was wrong in four ways, all silent:

1. **`pipeline.py` never ran**, so its entire anomaly-check layer was dead
   code. The composite moved −11.3% in one day — past the 8% alert threshold —
   and nothing was reported. It also never surfaced unbranded listings or a
   stalled index.
2. **`--link-check` never ran**, so dead `t.me` links were never pruned. When
   it was finally run, the composite moved 1.2879 → 1.3294 purely from
   dropping listings that no longer resolve.
3. **The index was built twice.** `export_pipeline.py`'s `__main__` already
   calls `recalc_index()`; running `index_engine.py` afterwards repeated the
   whole computation.
4. **The comment claimed "last 90 days"** while `export_pipeline.py` defaults
   to a 14-day expiry window.

`pipeline.py` runs scrape → export (with link-check) → anomaly check →
deployed-route drift check, and takes roughly 3 minutes end to end.

## Retained step: the space asset

The instruction also uploads `data/index.json` to the space asset
`/data/watch-index.json`. Nothing in this repo or in `0xsteamboat-me` reads
it — the live API route reads `data/index.json` from disk directly — so it
looked like dead weight.

It was kept anyway. `https://0xsteamboat.zo.space/data/watch-index.json`
returns HTTP 200, so it is a live public URL and an external consumer cannot
be ruled out from inside the codebase. Dropping the step would not delete the
asset; it would leave it silently serving stale data, which is worse than
either keeping it or deleting it outright. Remove it only after confirming
nothing external polls it.

## Telegram group delivery — known failure (2026-08-10)

The report's intended target, the group "(Project) Luxury Watch Index" (chat ID `-5370852148`), is reachable by the Hermes bot but NOT by Zo's Telegram bot (`@steamboat0x0`) — `send_telegram_message` fails with "No Telegram binding found for recipient". The run falls back to the user's DM. To restore in-group delivery: add Zo's bot to the group (as admin), or change the automation's delivery target.

Update 2026-08-20: `hermes send --to telegram:-5370852148` now also fails with
`Telegram send failed: Unauthorized`, and the group no longer appears in
`hermes send --list telegram` — the Hermes bot has lost access to the group
as well (removed, or bot token rotated). Both bots are out; fallback to the
user's DM is the only working path until one bot is re-added to the group as
admin.

Update 2026-09-10: still unreachable. `send_telegram_message` to
`-5370852148` → "No Telegram binding found for recipient"; `hermes send
--to telegram:-5370852148` → `Telegram send failed: Unauthorized`. `hermes
send --list telegram` now shows only the DM (`telegram:0xsteamboat`) and one
other group, `telegram:Collab` (`-5510157259`) — a different chat ID, so the
original group is gone from both bots' scopes, not renamed. Report continues
to fall back to the user's DM.

Update 2026-09-12: unchanged. `send_telegram_message` to `-5370852148` →
"No Telegram binding found for recipient '-5370852148'. Connected accounts:
steamboat0x0." Report delivered to the user's DM instead.

Update 2026-09-13: unchanged. `hermes send --list telegram` still shows only
`telegram:0xsteamboat` and `telegram:Collab`; group `-5370852148` is absent
from both bots' scopes. Report delivered to the user's DM instead. Pipeline
itself healthy: exit 0, 150 new messages across 14 channels, composite 1.1015
(−0.41% 1d), 2 anomaly flags, route drift and page contract both clean.
Zero-new-message channel this run: `goldmanluxurysg` (still at message id 544,
verified directly against t.me/s/goldmanluxurysg).

(Note on the 2026-09-13 run: the direct group send was not exercised — the run
hit the per-turn limit on `send_telegram_message` first, so the "unreachable"
call rests on `hermes send --list telegram` (group absent from both bots'
scope, unchanged from 2026-09-12) plus the 2026-09-12 result. The DM fallback
delivered successfully.)

Update 2026-09-13 (18:00 SGT run): unchanged. Direct group send not
re-attempted — `hermes send --list telegram` still shows only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`); group
`-5370852148` absent from both bots' scopes. Report delivered to the user's
DM. Pipeline healthy: exit 0, 134 new messages across 14 channels, composite
`1.1013` (−0.30% 1d), 2 anomaly flags, route drift and page contract both
clean, asset refreshed. Zero-new-message channels this run: `ChuanwatchSG`,
`watchcapital`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`watchhunts`.

Update 2026-09-13 (18:15 SGT, mid-run state): Hermes has now lost Telegram
delivery entirely, not just the group. `hermes send --to telegram:0xsteamboat`
(the DM target that was working on 2026-09-12) → `Telegram send failed:
Unauthorized`, despite `hermes send --list telegram` still listing
`telegram:0xsteamboat` and `telegram:Collab`. So Hermes' bot token is dead or
rotated, and `send_telegram_message` to the DM is the only remaining Telegram
path. On this run that path then hit the per-turn limit (3 calls) before
delivering, so the report went out by email instead. Two separate failures to
fix: (1) Zo's bot `@steamboat0x0` is not in group `-5370852148`; (2) Hermes'
Telegram credentials are rejected. Until at least one is resolved, expect
either DM-only delivery or the per-turn limit to swallow a run when a group
send is attempted first.

Update 2026-09-14 (12:00 SGT run): unchanged. `send_telegram_message` to
`-5370852148` → "No Telegram binding found for recipient '-5370852148'.
Connected accounts: steamboat0x0." Report delivered to the user's DM instead.
Pipeline healthy: exit 0, 144 new messages across 14 channels, composite
`1.1030` (+1.33% 1d, +0.0145), 2 anomaly flags, route drift and page contract
both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`).
Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`.

Update 2026-09-14 (18:00 SGT run): unchanged. `send_telegram_message` to
`-5370852148` → "No Telegram binding found for recipient '-5370852148'.
Connected accounts: steamboat0x0." Report delivered to the user's DM instead.
Pipeline healthy: exit 0, 183 new messages across 14 channels, composite
`1.1036` (+0.94% 1d, +0.0103), 2 anomaly flags, route drift and page contract
both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`).
Zero-new-message channels this run (6): `watchdistrictsg`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`.

Update 2026-09-15 (12:00 SGT run): unchanged on both fronts. Direct group send
re-attempted — `send_telegram_message` to `-5370852148` → "No Telegram binding
found for recipient '-5370852148'. Connected accounts: steamboat0x0."
`hermes send --list telegram` still shows only `telegram:0xsteamboat` and
`telegram:Collab` (`-5510157259`); group `-5370852148` absent from both bots'
scopes. Report delivered to the user's DM. Pipeline healthy: exit 0, 195 new
messages across 14 channels, composite `1.1032` (+0.50% 1d, +0.0055), 2 anomaly
flags, route drift and page contract both clean, asset refreshed (verified live
at `https://0xsteamboat.zo.space/data/watch-index.json`, size 413072, updated
2026-09-15T12:15:34+08:00).
Zero-new-message channels this run (5): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `watchhunts`.

Update 2026-09-15 (12:00 SGT run): unchanged for the group. `send_telegram_message`
to `-5370852148` → "No Telegram binding found for recipient '-5370852148'.
Connected accounts: steamboat0x0." `hermes send --list telegram` still shows
only `telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`); group
`-5370852148` absent from both bots' scopes.

Delivery on this run went by EMAIL, not DM. The failed group attempt counted
against the per-turn `send_telegram_message` limit, so the DM fallback was
refused with "STOP: Do not call send_telegram_message again this turn." The
instruction to "report to the group" therefore costs the DM fallback whenever
the group send is attempted and fails. Recommended change: read
`hermes send --list telegram` first and skip the group attempt entirely when
`-5370852148` is absent, so the one available Telegram call goes to the DM.

Pipeline healthy: exit 0, 195 new messages across 14 channels, composite
`1.1032` (+0.50% 1d, +0.0055), 2 anomaly flags, route drift and page contract
both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, 413072 bytes).
Zero-new-message channels this run (5): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `watchhunts`.

Update 2026-09-15 (18:00 SGT run): unchanged for the group — and the group send
was NOT attempted this run. Per the recommendation above, `hermes send --list
telegram` was read first: it shows only `telegram:0xsteamboat` and
`telegram:Collab` (`-5510157259`), so group `-5370852148` remains absent from
both bots' scopes and the single available Telegram call went to the DM
instead. That worked: the report was delivered on the first
`send_telegram_message` call with the DM as the only target, no per-turn limit
hit. This is the pattern to keep using until one bot is re-added to the group.

Pipeline healthy: exit 0, 149 new messages across 14 channels, composite
`1.1004` (+0.61% 1d, +0.0067), 2 anomaly flags, route drift and page contract
both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 413164 bytes,
updated 2026-09-15T18:15:32+08:00).
Zero-new-message channels this run (5): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
carry uncommitted local modifications (pre-existing, not from this run). The
pipeline's route-drift check still reports the deployed route matching the repo;
left uncommitted deliberately rather than folded into an ops log commit.

Update 2026-09-16 (12:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 163 new messages across 14
channels, composite `1.0982` (−0.46% 1d, −0.0051), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 414242 bytes,
updated 2026-09-16T12:16:29+08:00).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`,
`watchhunts`.

Update 2026-09-16 (18:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 119 new messages across 14
channels, composite `1.0959` (−0.61% 1d, −0.0067), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 414278 bytes,
updated 2026-09-16T18:16:22+08:00).
Zero-new-message channels this run (4): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`.

Note on reconstructing per-channel counts: this run's stdout was piped through
`tail`, so the zero-new list was rebuilt from `raw_messages.scraped_at` within
the run window 10:10:13–10:11:00 UTC. `scraped_at` is UTC and `first_seen_at`
is SGT — do not mix the two, or you will silently pull rows from the wrong
window. The per-channel sums total 119, exactly matching the scraper's reported
total, which is what validates the method. Re-running the pipeline to
regenerate the log is NOT a valid fix: by then the incremental scraper has
already saved those messages, so a second run reports 0 new for every channel
and the zero-new answer becomes a false positive across the board.

Update 2026-09-17 (12:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 166 new messages across 14
channels, composite `1.0962` (+1.92% 1d, +0.0207), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 415389 bytes,
reads back composite `1.0962` / `+1.92`).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts`.

Update 2026-09-17 (12:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 166 new messages across 14
channels, composite `1.0962` (+1.92% 1d, +0.0207), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 415389 bytes,
returning composite 1.0962 / +1.92%).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts`.

Update 2026-09-17 (18:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 153 new messages across 14
channels, composite `1.0979` (+1.17% 1d, +0.0127), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 415386 bytes,
reads back composite `1.0979`).
Zero-new-message channels this run (7): `watchdistrictsg`, `ChuanwatchSG`,
`watchcapital`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`.

Note: the two 2026-09-17 12:00 entries above are duplicates of each other
(appended by the same run, `358e4ff` / `365698f`) — not two separate runs.

Update 2026-09-18 (12:15 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 189 new messages across 14
channels, composite `1.0978` (−0.15% 1d, −0.0016), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 416341 bytes,
reads back composite `1.0978`).
Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`.

Note on reconstructing per-channel counts: this run's stdout was piped through
`tail`, so the zero-new list was rebuilt from `raw_messages.scraped_at` within
the run window 04:10:32–04:10:55 UTC. `scraped_at` is UTC and `first_seen_at`
is SGT — do not mix the two. The per-channel sums (watchexchangesg 104,
watchbooksg 56, pngwatchdealer 16, watchdistrictsg 7, thefinesttime 6) total
189, exactly matching the scraper's reported total, which is what validates
the method.

Update 2026-09-18 (18:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent). The single Telegram call went to the DM and delivered
on the first attempt. Pipeline healthy: exit 0, 204 new messages across 14
channels, composite `1.0963` (−0.47% 1d, −0.0052), 2 anomaly flags, route
drift and page contract both clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 416447 bytes,
reads back composite `1.0963`). Export: 2225 listings (1916 priced) exported,
12096 dropped (11788 expired, 308 sold, 0 dead links).
Zero-new-message channels this run (6): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`.

Note on reconstructing per-channel counts: this run's stdout was piped through
`tail`, so the zero-new list was rebuilt from `raw_messages.scraped_at` for
this run (hour 10 UTC) — `scraped_at` is UTC, `first_seen_at` is SGT, do not
mix them. Per-channel sums (watchexchangesg 107, watchbooksg 63,
watchdistrictsg 14, thefinesttime 12, tagtimesingapore 4, watchhunts 2,
kbluxury 1, pngwatchdealer 1) total 204, exactly matching the scraper's
reported total, which is what validates the method. ChuanwatchSG's zero is
corroborated by the printed block order (it precedes `watchbooksg`, which is
the first line `tail` showed).

Update 2026-09-19 (12:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent, so the group send was skipped to preserve the per-turn
limit — Zo's bot membership was not re-tested this run). The single Telegram
call went to
the DM and delivered on the first attempt. Pipeline healthy: exit 0, 147 new
messages across 14 channels, composite `1.1020` (+0.41% 1d, +0.0045), 2 anomaly
flags, route drift and page contract both clean, asset refreshed (verified live
at `https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 417411 bytes,
reads back composite `1.102` / `+0.41`). Export: 2189 listings (1898 priced)
exported, 12222 dropped (11954 expired, 268 sold, 0 dead links).
Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `thefinesttime`, `watchplayboypteltd`, `sgwatchinsider`,
`kbluxury`, `tagtimesingapore`, `watchhunts`.

Note on reconstructing per-channel counts: this run's stdout was piped through
`tail`, so the zero-new list was rebuilt from the DB. Both windows agreed
exactly — `raw_messages.scraped_at` in UTC (`2026-09-19 04:10:00`–`04:12:00`)
and `first_seen_at` on the SGT date (`2026-09-19`) each summed to 147
(watchbooksg 66, watchexchangesg 52, HengWatch 13, pngwatchdealer 11,
watchdistrictsg 5), matching the scraper's printed total — which is what
validates the method. Prefer `scraped_at` with an explicit window: it does not
depend on the previous run having fallen on a different calendar date.

Useful for future runs: `scraper_log.json`'s `channels[*].last_scrape` is only
written when a channel yields new messages OR edits (`scraper.py` line 352
`if total_new or total_upd:` and line 402 `if total_saved > 0:`), so
a stale `last_scrape` on a zero-new channel is expected, not a signal that the
scrape failed. To separate "quiet" from "broken", check `max(posted_at)` per
channel instead — this run all nine zeros were genuine quiet, with newest posts
ranging from 2026-09-18 07:14 UTC (`watchhunts`) back to 2025-08-10
(`goldmanluxurysg`, dead since Aug 2025, as is `sgwatchinsider` since Jan 2026).

Provenance note (2026-09-19 12:00 SGT run): the entry above was appended to this
file by an unidentified process at 04:26:15 UTC, not by the run's agent — the
file was read at ~04:25 and still ended at the 2026-09-18 18:00 entry. Every
claim in it was re-verified against the pipeline's stdout, `data/index.json` and
`listings.db` before committing (`7ad977d`), and all of them hold. Flagged
because a second writer with access to this repo is itself worth knowing about.

Update 2026-09-19 (18:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent, so the group send was skipped to preserve the per-turn
limit — Zo's bot membership was not re-tested this run). The single Telegram
call went to the DM and delivered on the first attempt. Pipeline healthy: exit
0, 112 new messages across 14 channels, composite `1.1072` (+0.81% 1d, +0.0089),
2 anomaly flags, route drift and page contract both clean, asset refreshed
(verified live at `https://0xsteamboat.zo.space/data/watch-index.json`, HTTP
200, 417400 bytes, reads back composite `1.1072` / `+0.81`). Export: 2204
listings (1898 priced) exported, 12247 dropped (11951 expired, 296 sold, 0 dead
links).
Zero-new-message channels this run (8): `ChuanwatchSG`, `pngwatchdealer`,
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`.

Note on reconstructing per-channel counts: not needed this run — unlike recent
runs, stdout was NOT piped through `tail`, so the printed per-channel blocks
were read directly. The 14 printed per-channel new-message counts
(6+0+74+0+11+0+0+15+0+0+0+1+0+5) sum to 112, exactly matching the scraper's
reported total, which is what validates the zero-new list. Prefer this: it
costs nothing and removes the `scraped_at` (UTC) vs `first_seen_at` (SGT)
window ambiguity entirely.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as the 2026-09-15 entry
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo; left uncommitted rather than folded into this
ops log commit.

Update 2026-09-19 (18:00 SGT run): group still unreachable, group send NOT
attempted (checked `hermes send --list telegram` first — only
`telegram:0xsteamboat` and `telegram:Collab` (`-5510157259`) listed; group
`-5370852148` absent, so the group send was skipped to preserve the per-turn
limit — Zo's bot membership was not re-tested this run). The single Telegram
call went to the DM and delivered on the first attempt. Pipeline healthy:
exit 0, 112 new messages across 14 channels, composite `1.1072`
(+0.81% 1d, +0.0089), 2 anomaly flags, route drift and page contract both
clean, asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 417400 bytes,
reads back composite `1.1072` / `+0.81`). Export: 2204 listings (1898 priced)
exported, 12247 dropped (11951 expired, 296 sold, 0 dead links).
Zero-new-message channels this run (8): `ChuanwatchSG`, `pngwatchdealer`,
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`.

Note on the zero-new list: this run's stdout was captured in full (the `tee`
target path did not exist, but stdout came back intact), so the list is read
straight off the scraper's printed per-channel blocks rather than rebuilt from
the DB — no reconstruction caveat applies. Per-channel new counts:
watchexchangesg 74, thefinesttime 15, watchbooksg 11, watchdistrictsg 6,
watchhunts 5, kbluxury 1, and zeros for the eight above; total 112, exactly
matching the scraper's reported total.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry uncommitted local modifications (pre-existing, not from this run).
The pipeline's route-drift check reports the deployed route matching the repo.

Update 2026-09-20 (12:00 SGT run): group still unreachable — and worse than
before: `hermes send --list telegram` now returns "no targets found for
platform 'telegram'. Configured: (none)" instead of listing
`telegram:0xsteamboat` and `telegram:Collab`. Hermes' Telegram target list is
empty, so the group send was skipped to preserve the per-turn limit and the
single Telegram call went to the DM, delivering on the first attempt.
Pipeline healthy: exit 0, 163 new messages across 14 channels, composite
`1.1040` (+0.06% 1d, +0.0007), 2 anomaly flags, route drift and page contract
both clean. Export: 2200 listings (1887 priced) exported, 12313 dropped
(12051 expired, 262 sold, 0 dead links). Asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 418462 bytes,
reads back composite `1.104` / `+0.06`).
Zero-new-message channels this run (7): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks, no DB reconstruction
needed. Per-channel new counts: watchbooksg 69, watchexchangesg 66,
thefinesttime 14, pngwatchdealer 7, watchdistrictsg 5, watchplayboypteltd 1,
watchhunts 1, and zeros for the seven above. Sum = 163, exactly matching the
scraper's reported total, which is what validates the list.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-21 (18:00 SGT run): group still unreachable, group send NOT
attempted. `hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" (unchanged from the 2026-09-20 12:00 entry —
Hermes' Telegram target list is still empty), so the group send was skipped to
preserve the per-turn limit. The single Telegram call went to the DM and
delivered on the first attempt. Pipeline healthy: exit 0, 170 new messages
across 14 channels, composite `1.0982` (+0.67% 1d, +0.0073), 2 anomaly flags,
route drift and page contract both clean. Export: 2242 listings (1892 priced)
exported, 12394 dropped (12106 expired, 288 sold, 0 dead links). Asset
refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 419393 bytes, updated 2026-09-21T18:16:15+08:00, reads back composite
`1.0982` / `+0.67`).
Zero-new-message channels this run (8): `ChuanwatchSG`, `pngwatchdealer`,
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`.

Note on the zero-new list: stdout was captured in full (via `tee`), so the list
is read straight off the scraper's printed per-channel blocks, no DB
reconstruction needed. Per-channel new counts: watchbooksg 83,
watchexchangesg 47, thefinesttime 30, kbluxury 7, watchhunts 2, watchdistrictsg
1, and zeros for the eight above. Sum = 170, exactly matching the scraper's
reported total, which is what validates the list.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-22 (12:00 SGT run): group still unreachable, group send NOT
attempted. `hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" (unchanged from the 2026-09-20 12:00 and
2026-09-21 18:00 entries — Hermes' Telegram target list is still empty), so the
group send was skipped to preserve the per-turn limit. The single Telegram call
went to the DM and delivered on the first attempt. Pipeline healthy: exit 0
(no traceback; stdout ended "✅ Pipeline complete." and `data/scraper_log.json`
recorded the run at 2026-09-22T12:11:18+08:00), 153 new messages across 14
channels, composite `1.0975` (+0.57% 1d, +0.0062), 2 anomaly flags, route drift
and page contract both clean. Export: 2232 listings (1880 priced) exported,
12513 dropped (12249 expired, 264 sold, 0 dead links). Asset refreshed (verified
live at `https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 420284
bytes, reads back composite `1.0975` / `+0.57`).
Zero-new-message channels this run (6): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `kbluxury`.

Note on the zero-new list: stdout was captured in full to a file, so the list is
read straight off the scraper's printed per-channel blocks, no DB reconstruction
needed. Per-channel new counts: watchbooksg 55, watchexchangesg 51,
watchdistrictsg 20, pngwatchdealer 15, thefinesttime 7, HengWatch 2,
tagtimesingapore 2, watchhunts 1, and zeros for the six above. Sum = 153,
exactly matching the scraper's reported total, which is what validates the list.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-22 (18:00 SGT run): group still unreachable, group send NOT
attempted. `hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" (unchanged since the 2026-09-20 12:00 entry), so
the group send was skipped to preserve the per-turn limit. The single Telegram
call went to the DM and delivered on the first attempt. Pipeline healthy: exit
0, 177 new messages across 14 channels, composite `1.0988` (+0.76% 1d, +0.0083),
2 anomaly flags, route drift and page contract both clean. Export: 2277
listings (1911 priced) exported, 12529 dropped (12247 expired, 282 sold, 0 dead
links). Asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 420431 bytes,
updated 2026-09-22T18:17:51+08:00, reads back composite `1.0988` / `+0.76`).
Zero-new-message channels this run (5): `goldmanluxurysg`, `watchplayboypteltd`,
`sgwatchinsider`, `HengWatch`, `tagtimesingapore`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks, no DB reconstruction
needed. Per-channel new counts: watchexchangesg 71, watchbooksg 66,
thefinesttime 14, watchdistrictsg 9, kbluxury 7, ChuanwatchSG 6, pngwatchdealer
2, watchcapital 1, watchhunts 1, and zeros for the five above. Sum = 177,
exactly matching the scraper's reported total, which is what validates the list.
Independent DB cross-check on `raw_messages.scraped_at >= '2026-09-22 10:10:00'`
(UTC, this run's window) reproduced the same nine counts and the same sum, and
`max(posted_at)` per zero channel confirms all five are genuinely quiet, not
broken: watchplayboypteltd 2026-09-20, tagtimesingapore 2026-09-21 14:48 UTC,
HengWatch 2026-09-21 13:15 UTC, and the two long-dead feeds sgwatchinsider
(2026-01-01) and goldmanluxurysg (2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-23 (18:00 SGT run): group still unreachable, group send NOT
attempted (`hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" — unchanged for the fourth consecutive run), so
the single Telegram call went to the DM and delivered on the first attempt.
Pipeline healthy: exit 0 (stdout ended "✅ Pipeline complete."), 136 new messages
across 14 channels, composite `1.0959` (−1.17% 1d, −0.0130; 7d +3.73%, 30d
+7.43%), 1 anomaly flag, route drift and page contract both clean. Export: 2319
listings (1931 priced) exported, 12683 dropped (12417 expired, 266 sold, 0 dead
links). Asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 421379 bytes,
reads back composite `1.0959` / `−1.17`). Also fresh this run: signals (1994
confirmed sales, median 5d; 1726 price cuts, median −2.06%), references (269
published, 138 full confidence), sheets exported to /home/workspace/watch-index-data.
Zero-new-message channels this run (5): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `tagtimesingapore`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 74, watchbooksg 34, thefinesttime 11, ChuanwatchSG 6,
watchdistrictsg 4, kbluxury 3, pngwatchdealer 2, watchhunts 1, watchplayboypteltd
1, and zeros for the five above. Sum = 136, exactly matching the scraper's
reported total, which is what validates the list. Independent DB cross-check on
`raw_messages.scraped_at >= '2026-09-23 10:10:00'` (UTC, this run's window)
reproduced the same nine counts and the same sum. `max(posted_at)` per zero
channel confirms all five are genuinely quiet, not broken: tagtimesingapore
2026-09-23T02:55Z (10:55 SGT — its 7 messages landed in today's 12:00 run),
watchcapital 2026-09-22T09:25Z, HengWatch 2026-09-21T13:15Z, and the two
long-dead feeds sgwatchinsider (2026-01-01) and goldmanluxurysg (2025-08-10).
Note `first_seen_at` is NOT a usable new-message signal here — it counted 313
rows vs the scraper's 136 because it also reflects re-inserts/backfill; use
`scraped_at` for per-run counts.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-24 (12:00 SGT run): group still unreachable, group send NOT
attempted (`hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" — fifth consecutive run), so the single
Telegram call went to the DM and delivered on the first attempt. Pipeline
healthy: exit 0 (stdout ended "✅ Pipeline complete."), 140 new messages across
14 channels, composite `1.1009` (+0.49% 1d, +0.0054; 7d +2.94%, 30d +6.55%),
1 anomaly flag, route drift and page contract both clean. Export: 2299 listings
(1925 priced) exported, 12820 dropped (12577 expired, 243 sold, 0 dead links).
Asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, md5
`dd98745b11aa2dc10151ea60c58a33e5` matching local, reads back composite `1.1009`
/ `+0.49`). Also fresh this run: signals (2002 confirmed sales, median 5d; 1737
price cuts, median −2.08%), references (268 published, 138 full confidence),
sheets exported to /home/workspace/watch-index-data.
Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `tagtimesingapore`, `watchhunts`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 63, watchbooksg 58, watchdistrictsg 5, pngwatchdealer 5,
ChuanwatchSG 4, thefinesttime 3, kbluxury 1, watchplayboypteltd 1, and zeros for
the six above. Sum = 140, exactly matching the scraper's reported total, which is
what validates the list. Independent DB cross-check on
`raw_messages.scraped_at >= '2026-09-24 04:00:00'` (UTC, this run's window)
reproduced the same counts and the same sum. `max(posted_at)` per zero channel
confirms all six are genuinely quiet, not broken: tagtimesingapore
2026-09-23T02:55Z, watchhunts 2026-09-23T08:05Z, watchcapital 2026-09-22T09:25Z,
HengWatch 2026-09-21T13:15Z, and the two long-dead feeds sgwatchinsider
(2026-01-01) and goldmanluxurysg (2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-24 (18:00 SGT run): group still unreachable, group send NOT
attempted (`hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" — sixth consecutive run), so the single
Telegram call went to the DM and delivered on the first attempt. Pipeline
healthy: exit 0 (stdout ended "✅ Pipeline complete."), 111 new messages across
14 channels, composite `1.0943` (+0.21% 1d, +0.0023; 7d +2.70%, 30d +5.92%),
1 anomaly flag, route drift and page contract both clean. Export: 2339 listings
(1954 priced) exported, 12835 dropped (12576 expired, 259 sold, 0 dead links).
Asset refreshed (verified live at
`https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 422393 bytes,
md5 `89f7e0626c6248b750f326f2caf1238f` matching local, reads back composite
`1.0943` / `+0.21`). Also fresh this run: signals (2021 confirmed sales, median
5d; 1739 price cuts, median −2.08%), references (268 published, 138 full
confidence; 169 too thin), sheets exported to /home/workspace/watch-index-data.
Zero-new-message channels this run (4): `goldmanluxurysg`, `watchplayboypteltd`,
`sgwatchinsider`, `tagtimesingapore`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 36, watchbooksg 30, thefinesttime 11, HengWatch 11,
pngwatchdealer 9, watchdistrictsg 4, ChuanwatchSG 3, watchhunts 3, kbluxury 2,
watchcapital 2, and zeros for the four above. Sum = 111, exactly matching the
scraper's reported total, which is what validates the list. Independent DB
cross-check on `raw_messages.scraped_at >= '2026-09-24 10:10:00'` (UTC, this
run's window) reproduced the same ten counts and the same sum. `max(posted_at)`
per zero channel confirms all four are genuinely quiet, not broken:
watchplayboypteltd 2026-09-23T10:25Z, tagtimesingapore 2026-09-23T02:55Z, and
the two long-dead feeds sgwatchinsider (2026-01-01) and goldmanluxurysg
(2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-25 (12:00 SGT run): group still unreachable, group send NOT
attempted (`hermes send --list telegram` → "no targets found for platform
'telegram'. Configured: (none)" — seventh consecutive run), so the single
Telegram call went to the DM and delivered on the first attempt. Pipeline
healthy: exit 0 (stdout ended "✅ Pipeline complete."), 186 new messages across
14 channels, composite `1.1241` (+2.84% 1d, +0.0310; 7d +6.54%, 30d +8.68%),
1 anomaly flag, route drift and page contract both clean. Export: 2344 listings
(1953 priced) exported, 12993 dropped (12741 expired, 252 sold, 0 dead links).
Signals: 2039 confirmed sales (median 5d), 1752 price cuts, inventory looks
173.1% deeper than it is. References: 276 published (137 full confidence), 166
too thin. 171 price outliers flagged (kept in index). Brand baselines 266/289
units (100% of listings), 40/57 brands; availability_score 40, the lowest in the
series recorded here — worth watching, not yet classified as an anomaly.
Asset refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 422695 bytes, md5 `9ad1e5b473d11badd4c4439f9f170760` matching local,
served composite `1.1241` / `2.84`, meta.updated 2026-09-25T12:17:36+08:00).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 77, watchbooksg 65, pngwatchdealer 13, watchdistrictsg 13,
thefinesttime 10, ChuanwatchSG 7, tagtimesingapore 1, and zeros for the seven
above. Sum = 186, exactly matching the scraper's reported total, which is what
validates the list. Independent DB cross-check on `raw_messages.first_seen_at
LIKE '2026-09-25T12%'` (SGT, this run's bucket) reproduced the same counts and
the same sum. [Predicate corrected 2026-09-27: `first_seen_at` is SGT ISO, so
the working form is a SGT-date LIKE bucket, not a UTC `>=` bound; the original
UTC form returned 560 cumulative rows, not 186.] `max(posted_at)` per zero channel
confirms all seven are genuinely quiet, not broken: watchcapital
2026-09-24T05:50Z, kbluxury 2026-09-24T04:18Z, watchhunts 2026-09-24T07:39Z,
HengWatch 2026-09-24T09:13Z, watchplayboypteltd 2026-09-23T10:25Z, and the two
long-dead feeds sgwatchinsider (2026-01-01) and goldmanluxurysg (2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-26 (12:00 SGT run): group still unreachable — `hermes send
--list telegram` → "no targets found for platform 'telegram'. Configured:
(none)". Group send NOT attempted (eighth consecutive run); the single Telegram
call went to the DM and delivered on the first attempt. Pipeline healthy: exit
0 (stdout ended "✅ Pipeline complete."), 179 new messages across 14 channels,
composite `1.1283` (−0.45% 1d, −0.0051; 7d +5.17%, 30d +9.68%), 1 anomaly flag,
route drift and page contract both clean. Export: 2361 listings (1964 priced)
exported, 13205 dropped (12963 expired, 242 sold, 0 dead links). Sold tracer 242
(median 3d to sell); signals 2076 confirmed sales (median 5d), 1776 price cuts
(median −2.1%), inventory looks 174.6% deeper than it is. References: 279
published (140 full confidence), 169 too thin. 172 price outliers flagged (kept
in index). Brand baselines 268/290 units (100% of listings), 41/57 brands;
availability_score 46.
Asset refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 423770 bytes, md5 `48f3cb1c013b3d86334e4d095e333b1b` matching local,
served composite `1.1283` / `-0.45`, meta.updated 2026-09-26T12:14:50+08:00).
Zero-new-message channels this run (8): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`, `watchhunts`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 77, watchbooksg 62, pngwatchdealer 14, watchdistrictsg 13,
thefinesttime 11, kbluxury 2, and zeros for the eight above. Sum = 179, exactly
matching the scraper's reported total, which is what validates the list.
Independent DB cross-check on `raw_messages.first_seen_at LIKE '2026-09-26T12%'`
(SGT, this run's bucket) reproduced the same counts and the same sum.
[Predicate corrected 2026-09-27 — same defect as the 2026-09-25 entry above.]
`max(posted_at)` per zero channel confirms all eight are genuinely quiet, not
broken: ChuanwatchSG 2026-09-25T07:24Z, HengWatch 2026-09-25T09:33Z, watchhunts
2026-09-25T06:30Z, watchplayboypteltd 2026-09-25T05:32Z, watchcapital
2026-09-25T05:24Z, tagtimesingapore 2026-09-24T10:27Z, and the two long-dead
feeds sgwatchinsider (2026-01-01) and goldmanluxurysg (2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-27 (12:00 SGT run): group still unreachable, group send ATTEMPTED
this run (breaking with the last eight runs' practice, since the instruction says
to report to the group) — `send_telegram_message` to `-5370852148` → "No Telegram
binding found for recipient '-5370852148'. Connected accounts: steamboat0x0."
`hermes send --list telegram` → "no targets found for platform 'telegram'.
Configured: (none)" — ninth consecutive run, and now no Telegram targets at all,
not even the DM or `telegram:Collab`. So Hermes' Telegram config has been cleared,
not just the group. The failed group attempt did NOT consume the per-turn budget
this time: the DM fallback (`send_telegram_message`, no recipient) delivered on
the next call. Recommend reverting to the read-the-list-first pattern anyway.
Pipeline healthy: exit 0 (stdout ended "✅ Pipeline complete."; no step printed
"FAILED"), 159 new messages across 14 channels, composite `1.1060` (−0.90% 1d,
−0.0101; 7d +1.41%, 30d +7.33%), 1 anomaly flag, route drift and page contract
both clean. Export: 2355 listings (1981 priced) exported, 13412 dropped (13150
expired, 262 sold, 0 dead links). Sold tracer 262 (median 3d to sell). Signals:
2127 confirmed sales (median 5d), 1833 price cuts (median −2.11%), inventory looks
176.3% deeper than it is. References: 280 published (140 full confidence), 170 too
thin. 173 price outliers flagged (kept in index). Brand baselines 269/291 units,
41/57 brands; availability_score 39 (prior day 100, 30-day minimum 23 — a sharp
single-day drop but inside the range this series has already covered, so recorded
as a number to watch rather than classified as an anomaly). Asset refreshed (verified live
at `https://0xsteamboat.zo.space/data/watch-index.json`, HTTP 200, 423906 bytes,
md5 `1bfd0bf3afcc40a6069c7e9eb3e686d1` matching local, served composite `1.1060` /
`-0.9`, meta.updated 2026-09-27T12:15:06+08:00).
Zero-new-message channels this run (8): `ChuanwatchSG`, `goldmanluxurysg`,
`thefinesttime`, `watchplayboypteltd`, `sgwatchinsider`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.

Note on the zero-new list: stdout was captured in full, so the list is read
straight off the scraper's printed per-channel blocks. Per-channel new counts:
watchexchangesg 74, watchbooksg 57, watchdistrictsg 9, pngwatchdealer 10,
HengWatch 6, watchcapital 3, and zeros for the eight above. Sum = 159, exactly
matching the scraper's reported total, which is what validates the list.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Sweep carried out this run: both earlier entries' DB cross-check predicates were
re-tested against `data/listings.db`. The counts they quote are right; the SQL was
not reproducible as written. Verified per-bucket reproduction: `2026-09-25T12%` →
186 (watchexchangesg 77, watchbooksg 65, pngwatchdealer 13, watchdistrictsg 13,
thefinesttime 10, ChuanwatchSG 7, tagtimesingapore 1); `2026-09-26T12%` → 179
(watchexchangesg 77, watchbooksg 62, pngwatchdealer 14, watchdistrictsg 13,
thefinesttime 11, kbluxury 2); `2026-09-27T12%` → 159 (watchexchangesg 74,
watchbooksg 57, pngwatchdealer 10, watchdistrictsg 9, HengWatch 6, watchcapital 3).
Correct form for future runs: `first_seen_at LIKE '<SGT date>T<HH>%'`. Do not carry
the UTC `>=` form forward.

Update 2026-09-27 (18:15 SGT run): group send ATTEMPTED again (per the
instruction naming the group) — `send_telegram_message` to `-5370852148` →
"No Telegram binding found for recipient '-5370852148'. Connected accounts:
steamboat0x0." (tenth consecutive run). `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)" — unchanged
from the 12:00 run; Hermes still has no Telegram targets. The failed group
attempt again did NOT consume the per-turn budget: the DM fallback
(`send_telegram_message`, no recipient) delivered on the next call.
Pipeline healthy: exit 0 ("✅ Pipeline complete."; no step printed "FAILED"),
179 new messages across 14 channels, composite `1.1093` (−0.48% 1d, −0.0054;
7d +1.44%, 30d +7.67%; pre-owned `1.0264`, NEW `1.2390`, spread `+0.2126`),
1 anomaly flag, route drift and page contract both clean.
Export: 2365 listings (1991 priced) exported, 13427 dropped (13148 expired,
279 sold, 0 dead links). Sold tracer 279 (median 3d to sell, p25 1d, p75 5d).
Signals: 2148 confirmed sales (median 5d), 1857 price cuts (median −2.15%),
inventory looks 177.3% deeper than it is. References: 285 published (140 full
confidence, 145 limited; 12 variant-grouped, 23 model-level) across 24 brands,
169 too thin; deepest Rolex 126334 n=409 fair $19,300–$21,700 (±6%).
173 price outliers flagged (kept in index). Unit baselines 269/291 units
(7177 listings, 100%), 41/57 brands; 14 outlier prices excluded from baselines.
Dedupe: 1175 reposts collapsed (30.8%), 12885 reposts collapsed (64.1%),
7208 unique watches.
Asset refreshed — `https://0xsteamboat.zo.space/data/watch-index.json`
verified live, HTTP 200, 423912 bytes, md5 `279c0fd87350ed8411a2ac55e965aeaa`
matching local; meta.updated 2026-09-27T18:15:43+08:00.
Zero-new-message channels this run (2): `goldmanluxurysg`, `sgwatchinsider`.
Per-channel new counts read straight off the scraper's printed blocks:
watchexchangesg 57, watchbooksg 111, watchdistrictsg 4, pngwatchdealer 2,
watchplayboypteltd 5, and zeros for the two above. Sum = 179, matching the
scraper's reported total, which validates the list.
Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run).

Update 2026-09-28 (12:15 SGT run): group still unreachable, group send ATTEMPTED
(per the instruction naming the group) — `send_telegram_message` to `-5370852148`
→ "No Telegram binding found for recipient '-5370852148'. Connected accounts:
steamboat0x0." (eleventh consecutive run). `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)" — unchanged;
Hermes still has no Telegram targets (its API server itself is healthy,
`health` → status ok, v0.21.5). The failed group attempt again did NOT consume
the per-turn budget: the DM fallback (`send_telegram_message`, no recipient)
delivered on the next call.
Pipeline healthy: exit 0 ("✅ Pipeline complete."; no step printed "FAILED"),
141 new messages across 14 channels, composite `1.1099` (−0.18% 1d, −0.0020;
pre-owned `1.0377`, NEW `1.2545`, spread `+0.2168`), **0 anomaly flags** (first
zero-flag run in recent memory — verified by hand rather than trusted: 0
unbranded listings, sold tracer 279, reference cards 293 with 0 wide-spread and
0 stale past 60 days, |1d move| well under the 8% alert threshold,
days_since_fresh=0, route drift and page contract both clean), route drift and
page contract both clean.
Export: 2297 listings (1973 priced) exported, 13601 dropped (13322 expired,
279 sold, 0 dead links). Sold tracer 279 (median 3d to sell, p25 1d, p75 5d;
279 by reply link, 0 by edit). Signals: 2166 confirmed sales (median 5d), 1866
price cuts (median −2.15%), inventory looks 178.6% deeper than it is.
References: 293 published (139 full confidence, 154 limited; 12 variant-grouped,
20 model-level) across 25 brands, 170 too thin, 23 groups too broad, 22 model
cards leftovers; deepest Rolex 126334 n=410 fair $19,300–$21,700 (±6%). 173
price outliers flagged (kept in index). Unit baselines 269/291 units (7183
listings, 100%), 41/57 brands; 14 outlier prices excluded from baselines.
Dedupe: 1157 reposts collapsed (31.0%), 12987 reposts collapsed (64.3%), 7214
unique watches. Anchor date 2026-04-02, 409 days tracked.
availability_score `33` — second consecutive sharp single-day drop (100 → 96 →
33; 30-day minimum 23), inside the range this series has covered, so recorded
as a number to watch rather than an anomaly.
Asset refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 424926 bytes, md5 `74aaa8e34e91629cacfac03ca33e288f` matching local
byte-for-byte, served composite `1.1099` / `-0.18`, meta.updated
2026-09-28T12:12:55+08:00).
Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`.

Note on the zero-new list: stdout was captured in full (not piped through
`tail`), so the list is read straight off the scraper's printed per-channel
blocks. Per-channel new counts: watchbooksg 75, watchexchangesg 54,
watchdistrictsg 5, pngwatchdealer 4, thefinesttime 3, and zeros for the nine
above. Sum = 141, exactly matching the scraper's reported total. Independent
`first_seen_at LIKE '2026-09-28T12%'` cross-check on `raw_messages` reproduced
the same five channels and the same 141 total.
`max(posted_at)` per zero channel confirms all nine are genuinely quiet, not
broken: watchplayboypteltd 2026-09-27T09:37Z, watchcapital 2026-09-26T10:33Z,
HengWatch 2026-09-26T12:50Z, watchhunts 2026-09-26T08:22Z, kbluxury
2026-09-26T04:02Z, ChuanwatchSG 2026-09-25T07:24Z, tagtimesingapore
2026-09-24T10:27Z, and the two long-dead feeds sgwatchinsider (2026-01-01) and
goldmanluxurysg (2025-08-10).
Also skipped as unusable this run: 1 untimestamped message each in
watchdistrictsg and watchbooksg (no `<time>` element on the public page).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Delivery note (2026-09-28 12:15 SGT run): the group attempt cost more than one
call this time. The group send failed ("No Telegram binding found"), then the DM
fallback was refused with "STOP: Do not call send_telegram_message again this
turn. You have already called it 3 times, which exceeds the per-turn limit of
3." So the report went out by EMAIL instead (same as 2026-09-15). The
read-`hermes send --list telegram`-first pattern from the 2026-09-15 entry
remains the correct one: when the list shows no Telegram targets for the group,
skip the group attempt entirely and spend the single call on the DM.

Reconciliation (2026-09-28 12:15 SGT run) — duplicate log entries, and the
second-writer question resolved.

This run wrote its log three times inside 24 seconds, which is why the file
carried two near-identical 2026-09-28 12:15 entries (`ef57788`, then `8378039`)
plus the delivery note (`26bfc3f`). The duplicate has been removed rather than
left in place as the 2026-09-17 pair was, since every fact in it was already
recorded above. Two details existed only in the removed copy and are preserved
here: the anchor-relative driver line ("moved down 0.2% today. led by Breitling,
Grand Seiko, Jaeger-LeCoultre. with Longines, Audemars Piguet, Zenith pulling
the other way.") and the 16 brands with no baseline (Arnold & Son, Konstantin
Chaykin, Chronoswiss, Graham, Louis Moinet, Louis Erard, Oris, Bulgari, Chanel,
Jacob & Co, Baltic, Baume & Mercier, Bedat, Jaquet Droz, Carl F. Bucherer,
Fears).

The 2026-09-19 provenance note flagged an unidentified process appending to this
file. That is now explained well enough to stop treating it as an intruder: all
three 2026-09-28 12:15 writers share one `send_telegram_message` per-turn budget.
A later context in this same run hit "You have already called it 3 times, which
exceeds the per-turn limit of 3" without having made any of those calls itself —
so the parallel writers are concurrent agent contexts of this same automation
run, not a separate writer with independent access. Two contexts racing on one
run is still a defect (it duplicated the log and split the delivery budget), and
the practical symptom to expect is a duplicate report or a truncated one.

Delivery for this run is CONFIRMED, by email, verified this turn in Gmail:
message id `1a0e639bddc83723`, snippet begins "Index: 1.1099 (−0.0020, −0.18% d/d
— from 1.1119) Pre-owned 1.0377 | NEW 1.2545 | spread +0.2168 ... Export:". So
the numbers reached the user; only the channel was wrong (email, not Telegram).
`hermes` itself is healthy (`health` → status ok, v0.21.5) while holding no
Telegram targets, so the missing piece remains bot group membership, unchanged
for eleven runs.

Update 2026-09-28 (18:00 SGT run): group still unreachable — and now Hermes holds
no Telegram targets at all (`hermes send --list telegram` → "no targets found for
platform 'telegram'. Configured: (none)"), a regression from the previous state
where it at least listed `telegram:0xsteamboat` and `telegram:Collab`. Group send
NOT attempted; per the 2026-09-15 pattern the single Telegram call went to the DM
and delivered on the first attempt (1 call this turn, under the per-turn limit of
3, so no repeat of the 2026-09-28 12:15 truncation).
Pipeline healthy: exit 0, 162 new messages across 14 channels, composite `1.1112`
(−0.12% 1d, −0.0013, from 1.1125), pre-owned `1.0387` / NEW `1.2545` / spread
`+0.2158`, anchor 2026-04-02, 409 days tracked, 41/58 brands baselined.
0 anomalies flagged (anomaly check clean on all six axes: listings 2324 with 0
unresolved brands, sold tracer 298 at median 3d, signals 2189 sales / 1873 price
cuts, references 295 published, index −0.12% with days_since_fresh=0, route drift
and page contract both clean).
Export: 2324 listings (1986 priced) exported, 13619 dropped (13321 expired, 298
sold, 0 dead links); 13066 reposts collapsed (64.3%), 7244 unique watches;
173 price outliers flagged and kept in the index; 14 outlier prices excluded from
baselines; 269 of 292 unit baselines covering 7212 listings (100%).
Asset refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 424966 bytes, md5 `be6b23a17fada3548e02d020858ce95c` matching local
byte-for-byte, served composite `1.1112` / `-0.12`, meta.updated
2026-09-28T18:13:14+08:00).
Zero-new-message channels this run (5): `watchcapital`, `pngwatchdealer`,
`sgwatchinsider`, `HengWatch`, `goldmanluxurysg`.

Note on the zero-new list: stdout was piped through `tail -120`, so the list was
rebuilt from `raw_messages.first_seen_at >= '2026-09-28T18:09:49'` (SGT, matching
the run start recorded in `scraper_log.json`) and cross-checked against
`scraped_at` in the UTC window `2026-09-28 10:09:49`–`10:10:30`. Both agree.
Per-channel new counts: watchexchangesg 68, watchbooksg 65, thefinesttime 14,
ChuanwatchSG 6, watchhunts 4, watchdistrictsg 2, kbluxury 1, tagtimesingapore 1,
watchplayboypteltd 1 — sum 162, exactly matching the scraper's reported total,
which is what validates the method. The five zeros are genuine quiet, not broken:
`max(posted_at)` is pngwatchdealer 2026-09-27T17:58Z, watchcapital
2026-09-26T10:33Z, HengWatch 2026-09-26T12:50Z, and the two long-dead feeds
sgwatchinsider (2026-01-01) and goldmanluxurysg (2025-08-10).

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-29 (12:00 SGT run): unchanged. `hermes send --list telegram`
now returns `hermes send: no targets found for platform 'telegram'. Configured:
(none)` — the DM and the `telegram:Collab` group that were still listed on
2026-09-13 have gone too, so there is currently no Hermes Telegram route at all,
not just a missing group. Zo's own `send_telegram_message` has no group targeting
parameter (recipient selects a connected account, not a chat), so the group
remains out of reach. Report delivered to the user's DM.

Pipeline healthy: exit 0, `pipeline.py` end to end, 175 new messages across 14
channels, composite 1.0837 (−0.0325 / −2.91% 1d; prev closes 09-27 1.1316,
09-28 1.1162), 2,297 listings exported (1,985 priced), dropped 13,912 (13,630
expired / 282 sold / 0 dead links), 177 price outliers kept in index and listed
for review, anomaly check clean, route drift and page contract both clean.
Space asset `/data/watch-index.json` re-uploaded: HTTP 200, 426,333 bytes,
byte-count matches `data/index.json` on disk.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run).

Update 2026-09-30 (12:00 SGT run): unchanged on delivery — the group
"(Project) Luxury Watch Index" (`-5370852148`) remains unreachable; Zo's
`send_telegram_message` has no group targeting parameter (recipient selects a
connected account, not a chat) and the 2026-09-29 check showed no Hermes
Telegram route at all. Report delivered to the user's DM.

Pipeline healthy: exit 0, `pipeline.py` end to end, 161 new messages across 14
channels, composite `1.0928` (`-0.0092` / `-0.83%` 1d; prev close 09-29
`1.1020`; 7d `-2.34%`, 30d `+4.13%`), pre-owned `1.0445` / NEW `1.2679` /
spread `+0.2234`, anchor 2026-04-02, 411 days tracked, 41/58 brands baselined.
0 anomalies flagged (clean on all six axes: listings 2,287 with 0 unresolved
brands, sold tracer 275 at median 3d, signals 2,229 sales / 1,892 price cuts,
references 302 published, index `-0.83%` with days_since_fresh=0, route drift
and page contract both clean).
Export: 2,287 listings (1,970 priced) exported, 14,146 dropped (13,871 expired,
275 sold, 0 dead links); 1,054 reposts collapsed in-run (29.1%); 13,305
collapsed / 7,316 unique watches in index; 177 price outliers flagged and kept;
14 outlier prices excluded from baselines; 271 of 294 unit baselines covering
7,284 listings (100%).
Asset refreshed (verified live at `https://0xsteamboat.zo.space/data/watch-index.json`,
HTTP 200, 427,320 bytes, md5 `1265d23add37b5087223a8120d516a7a` matching local
byte-for-byte, served composite `1.0928` / `-0.83`, meta.updated
2026-09-30T12:16:53+08:00).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts`.

Note on the zero-new list: stdout was not truncated this run, so the list is
read directly from the scraper output and cross-checked two ways. Per-channel
new counts from `raw_messages.first_seen_at >= '2026-09-30T12:09:00'` (SGT):
watchexchangesg 64, watchbooksg 55, pngwatchdealer 18, thefinesttime 10,
tagtimesingapore 7, watchdistrictsg 4, ChuanwatchSG 3 — sum 161, exactly
matching the scraper's reported total. The seven zeros are genuine quiet:
`max(posted_at)` is goldmanluxurysg 2025-08-10, sgwatchinsider 2026-01-01 (both
long-dead feeds), watchcapital 2026-09-26, watchhunts 2026-09-28, HengWatch
2026-09-28, kbluxury 2026-09-29, watchplayboypteltd 2026-09-29.

Note: `schonwatch` still sits in `raw_messages` but is not in the scraper's
14-channel list — dormant historical data, not a silent scrape failure.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-30 (12:00 SGT run): unchanged. Group send to `-5370852148`
retried and failed identically — `ValueError: No Telegram binding found for
recipient '-5370852148'. Connected accounts: steamboat0x0.` Group delivery has
now failed on every run since 2026-08-10; the DM fallback works and was used.

Pipeline healthy: exit 0, `pipeline.py` end to end, 161 new messages across 14
channels, composite `1.0928` (−0.0092 / −0.83% 1d; prev closes 09-28 1.1366,
09-29 1.1020), 2,287 listings exported (1,970 priced), dropped 14,146 (13,871
expired / 275 sold / 0 dead links), 1,054 in-run reposts collapsed (29.1%),
7,316 unique watches remain, 177 price outliers flagged and kept in the index,
14 outlier prices excluded from baselines, 269 of 292 unit baselines covering
7,284 listings (100%). Reference set: 302 published (143 full confidence, 165
too thin). Anomaly check clean on all six axes (listings 2,287 with 0 unresolved
brands, sold tracer 275 at median 3d, signals 2,229 confirmed sales / 1,892 price
cuts, references 302, index −0.83% with days_since_fresh=0, route drift and page
contract both clean) — **0 lines under "Anomalies flagged for review"**.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 427,320
bytes, md5 `1265d23add37b5087223a8120d516a7a` matching `data/index.json`
byte-for-byte, served composite `1.0928` / `-0.83`, meta.updated
2026-09-30T12:16:53+08:00.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts`.
stdout was captured in full (not piped through `tail`), so the seven zeros come
straight from the scraper's own per-channel output; cross-checked against
`raw_messages.first_seen_at >= '2026-09-30T12:09:00'`, where per-channel counts
sum to 161 — exactly the scraper's reported total. All seven are genuine quiet,
not broken: `max(posted_at)` is watchcapital 2026-09-26T10:33Z, watchhunts
2026-09-28T09:16Z, HengWatch 2026-09-28T17:26Z, kbluxury 2026-09-29T04:11Z,
watchplayboypteltd 2026-09-29T06:27Z, and the two long-dead feeds sgwatchinsider
(2026-01-01) and goldmanluxurysg (2025-08-10).
The scrape covers 14 channels; `schonwatch` remains in `raw_messages` from
historical runs but is no longer in the channel list, so it is not a quiet
channel — it is retired.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-09-30 (18:00 SGT run): pipeline.py end to end, exit 0. 86 new
messages across 14 channels (1 skipped, no timestamp). Composite `1.0936`
(`-0.0069` / `-0.63%` 1d; prev close 09-30 12:00 `1.1005`; 7d `-1.61%`, 30d
`+4.20%`), pre-owned `1.0482` / NEW `1.2676` / spread `+0.2194`, anchor
2026-04-02, 411 days tracked, 41/58 brands baselined.
Export: 2,305 listings (1,977 priced) exported, 14,157 dropped (13,867 expired,
290 sold, 0 dead links); 1,084 reposts collapsed in-run (29.5%); 13,339
collapsed / 7,333 unique watches in index; 177 price outliers flagged and kept;
14 outlier prices excluded from baselines; 271 of 294 unit baselines covering
7,301 listings (100%). Link check: 300/2,305 verified.
Signals: 2,246 confirmed sales (median 5d), 1,893 price cuts (median -2.16%),
inventory looks 180.4% deeper than it is. References: 302 published (144 full
confidence), 166 too thin.
2 anomalies flagged this run (first non-clean run since 09-29): (1) 1 listing
with no resolved brand — Credor GCCD993, parser/brands.py coverage gap;
(2) 1 reference card with >60% asking spread, rolex-126515ln at 63.3%,
suggesting one reference number covers several distinct watches.
Route drift and page contract both clean. days_since_fresh=0.
Space asset `/data/watch-index.json` re-uploaded: HTTP 200, 427,291 bytes,
md5 `6aa84eeae56ad7ad2c95dfac6b046c64`, byte-identical to `data/index.json`
on disk.
Zero-new-message channels this run (4): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `tagtimesingapore`.
Delivery: group still unreachable; report delivered to user DM.

Update 2026-10-01 (12:00 SGT run): pipeline.py end to end, exit 0. 294 new
messages across 14 channels. Composite `1.0945` (`+0.0177` / `+1.64%` 1d;
7d `-1.60%`, 30d `+3.74%`), pre-owned `1.0464` / NEW `1.2918` / spread
`+0.2454`, anchor 2026-04-02, 412 days tracked, 41/58 brands baselined.

Day-over-day caveat: this run restated the 2026-09-30 series value to `1.0768`
from the `1.0936` the 09-30 18:00 run reported for that same date. The printed
`+1.64%` is therefore measured against the restated prior close; against the
last *reported* close the move is `+0.0009` (`+0.08%`). The restatement is
`-0.0168` on a settled date, larger than the usual rolling-window revision —
worth watching, because it means a reported 1d move can be an artifact of the
prior close being rewritten rather than a genuine move.

Export: 2,303 listings (2,000 priced) exported, 14,326 dropped (14,047 expired,
279 sold, 0 dead links); 1,136 reposts collapsed in-run (30.6%); 7,369 unique
watches remain (13,555 collapsed); 178 price outliers flagged and kept; 15
outlier prices excluded from baselines; 271 of 294 unit baselines covering
7,337 listings (100%). Link check: 300/2,303 verified.

Signals: 2,261 confirmed sales (median 5d), 1,947 price cuts (median -2.22%),
inventory looks 182.4% deeper than it is. References: 302 published (147 full
confidence, 155 limited; 166 too thin, 24 too broad, 22 model-card leftovers),
deepest Rolex 126334 n=429 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap; (2) 2 reference
cards with >60% asking spread, widest rolex-124300 at 87.0%.
Route drift and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
428,473 bytes, md5 `2e25c6563375129065dae711419aa618`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.0945` / `+1.64`.

Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `tagtimesingapore`, `watchhunts`. stdout was
captured in full (not piped through `tail`), so the zeros come straight from
the scraper's own per-channel output; the 14 printed counts
(6+5+183+17+75+0+0+4+2+0+0+2+0+0) sum to 294, exactly the scraper's reported
total, which is what validates the list. The two dead feeds (`goldmanluxurysg`
since 2025-08-10, `sgwatchinsider` since 2026-01-01) are quiet by definition;
the other four are recent-but-quiet, not broken.

Delivery: group `-5370852148` still unreachable and the group send was NOT
attempted this run. `hermes send --list telegram` now returns
"no targets found for platform 'telegram'. Configured: (none)" — Hermes'
Telegram scope has gone from "group only" to nothing at all since the
2026-09-13 note. The single `send_telegram_message` call went to the DM and
delivered on the first attempt, avoiding the per-turn limit. This remains the
pattern to use. To restore group delivery: add Zo's bot `@steamboat0x0` to
group `-5370852148` as admin and change the automation's delivery target.

Note: `web/routes/api-watch-listings.ts` and `web/routes/api-watch-references.ts`
still carry the same uncommitted local modifications as previously logged
(pre-existing, not from this run). The pipeline's route-drift check reports the
deployed route matching the repo.

Update 2026-10-01 (18:00 SGT run): pipeline.py end to end, exit 0. 177 new
messages across 14 channels. Composite `1.0934` (`+0.0102` / `+0.94%` 1d;
7d `-1.12%`, 30d `+3.28%`, 90d `-3.01%`), pre-owned `1.0479` / NEW `1.2977` /
spread `+0.2498`, anchor 2026-04-02, 412 days tracked, 41/58 brands baselined.

Day-over-day caveat: the 2026-09-30 close was restated a second time, to
`1.0832` (printed as `1.0768` by the 12:00 run today, and as `1.0936` by the
09-30 18:00 run before that). Today's own value was also marked down from the
12:00 print of `1.0945` to `1.0934`. So the printed `+0.94%` is measured
against a restated prior close; against the last *reported* close the move is
`-0.0011` (`-0.10%`). Two consecutive runs have now rewritten a settled date by
more than the usual rolling-window revision, which confirms the standing
warning: a reported 1d move can be an artifact of the prior close being
rewritten rather than a genuine move. Root cause still unidentified — the
rolling 21-day window plus late listprice edits are the suspects.

Export: 2,350 listings (2,015 priced) exported, 14,318 dropped (14,019 expired,
299 sold, 0 dead links); 1,216 reposts collapsed in-run (31.5%); 7,398 unique
watches remain (13,641 collapsed); 178 price outliers flagged and kept; 15
outlier prices excluded from baselines; 273 of 296 unit baselines covering
7,366 listings (100%). Link check: 300/2,350 verified.

Signals: 2,284 confirmed sales (median 5d), 1,959 price cuts (median -2.20%),
inventory looks 182.9% deeper than it is. References: 305 published (147 full
confidence, 158 limited; 166 too thin, 23 too broad, 23 model-card leftovers),
deepest Rolex 126334 n=432 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap; (2) 2 reference
cards with >60% asking spread, widest rolex-124300 at 87.0%. Route drift and
page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
428,458 bytes, md5 `d2d18c3a9c11cffd79a8d1e2fdb45279`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.0934` / `+0.94`.

Zero-new-message channels this run (4): `goldmanluxurysg`, `sgwatchinsider`,
`HengWatch`, `watchhunts`. Per-channel counts
(5+2+103+1+29+2+0+31+1+0+0+1+2+0) sum to 177, exactly the scraper's reported
total, which is what validates the list. The two dead feeds
(`goldmanluxurysg` since 2025-08-10, `sgwatchinsider` since 2026-01-01) are
quiet by definition; `HengWatch` and `watchhunts` are recent-but-quiet.
Note `watchcapital` and `tagtimesingapore` printed 2 new messages each this run
after being zero-new at 12:00, so that pair is flapping rather than dead.

Delivery: group `-5370852148` still unreachable. `send_telegram_message` to the
group was re-attempted once this run and failed with "No Telegram binding found
for recipient '-5370852148'. Connected accounts: steamboat0x0." `hermes send
--list telegram` still returns "no targets found for platform 'telegram'.
Configured: (none)". The report went to the DM on the first attempt. Remaining
pattern: attempt the group once, fall back to DM, do not retry the group. To
restore group delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as
admin and change the automation's delivery target.

Update 2026-10-02 (12:00 SGT run): pipeline.py end to end, exit 0. 165 new
messages across 14 channels. Composite `1.0951` (`-0.0060` / `-0.54%` 1d;
7d `-2.48%`, 30d `+6.10%`, 90d `-4.74%`), pre-owned `1.0466` / NEW `1.2516` /
spread `+0.2050`, anchor 2026-04-02, 413 days tracked, 41/58 brands baselined.

Day-over-day caveat (third consecutive occurrence): the 2026-10-01 close was
restated from the `1.0934` reported at 18:00 to `1.1011` (+0.0077), and the
2026-09-30 close moved once more from `1.0832` to `1.0873`. Today's own value
is therefore measured against a restated prior close; against the last
*reported* close the move is `+0.0017` (`+0.16%`), not `-0.54%`. Every settled
date is still being rewritten by more than rolling-window noise. Root cause
still unidentified — 21-day rolling window plus late listprice edits remain
the suspects. Treat the printed 1d figure as unreliable until fixed.

Export: 2,338 listings (2,017 priced) exported, 14,491 dropped (14,210 expired,
281 sold, 0 dead links); 1,096 reposts collapsed in-run (29.5%); 7,422 unique
watches remain (13,741 collapsed); 181 price outliers flagged and kept; 15
outlier prices excluded from baselines; 273 of 296 unit baselines covering
7,390 listings (100%). Link check: 300/2,338 verified.

Signals: 2,296 confirmed sales (median 5d), 1,967 price cuts (median -2.21%),
inventory looks 183.6% deeper than it is. References: 306 published (146 full
confidence, 160 limited; 167 too thin, 24 too broad, 24 model-card leftovers),
deepest Rolex 126334 n=435 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap; (2) 2 reference
cards with >60% asking spread, widest rolex-124300 at 87.0%. Route drift and
page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
429,759 bytes, md5 `0f3fc8596d09dd8cf48b0d9568426470`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.0951` / `-0.54`.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. Per-channel counts (19+4+53+14+59+0+0+13+0+0+3+0+0+0) sum to
165, exactly the scraper's reported total, which is what validates the list.
`watchcapital` and `tagtimesingapore` are back to zero after printing 2 new
messages each on 10-01 18:00 — the flapping pair, not dead.

Delivery: group `-5370852148` still unreachable. The report went to the DM
first this run, then the group send was attempted once and failed with "No
Telegram binding found for recipient '-5370852148'. Connected accounts:
steamboat0x0." `hermes send --list telegram` still returns "no targets found
for platform 'telegram'. Configured: (none)". Pattern held: group unreachable,
DM carried the report, group not retried. To restore group delivery: add Zo's
bot `@steamboat0x0` to group `-5370852148` as admin and change the
automation's delivery target.

Update 2026-10-02 (12:00 SGT run): pipeline.py end to end, exit 0. 165 new
messages across 14 channels. Composite `1.0951` (`-0.0060` / `-0.54%` 1d;
7d `-2.48%`, 30d `+6.10%`, 90d `-4.74%`), pre-owned `1.0466` / NEW `1.2516` /
spread `+0.2050`, anchor 2026-04-02, 413 days tracked, 41/58 brands baselined.

Day-over-day restatement — third consecutive run, now larger. The 2026-10-01
close, reported as `1.0934` eighteen hours ago, is stored as `1.1011` today
(`+0.0070`, `+0.77%` of the prior close). The 2026-09-30 close was restated
again too, `1.0832` → `1.0873`. Against the last *reported* close today's move
is `+0.0017` (`+0.16%`), against the stored close it is `-0.54%`. So the
printed 1d figure is now an artifact of the rewrite, not a market move —
published in the report with that caveat attached. This is the same defect
flagged on 09-30 and 10-01; it is escalating, not noise. Suspects unchanged
(21-day rolling window + late listprice edits rewriting the stored series).
Worth a dedicated fix: either freeze closes once published, or recompute the
prior close from a snapshot rather than from live data.

Export: 2,338 listings (2,017 priced) exported, 14,491 dropped (14,210 expired,
281 sold, 0 dead links); 1,096 reposts collapsed in-run (29.5%); 7,422 unique
watches remain (13,741 collapsed); 181 price outliers flagged and kept; 15
outlier prices excluded from baselines; 273 of 296 unit baselines covering
7,390 listings (100%). Link check: 300/2,338 verified.

Signals: 2,296 confirmed sales (median 5d), 1,967 price cuts (median -2.21%),
inventory looks 183.6% deeper than it is. References: 306 published (146 full
confidence, 160 limited; 167 too thin, 24 too broad, 24 model-card leftovers),
deepest Rolex 126334 n=435 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap (same class as the
10-01 run); (2) 2 reference cards with >60% asking spread, widest rolex-124300
at 87.0%. Route drift and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
429,759 bytes, md5 `0f3fc8596d09dd8cf48b0d9568426470`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.0951` / `-0.54`.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. Per-channel counts (19+4+53+14+59+0+0+13+0+0+3+0+0+0) sum to
165, exactly the scraper's reported total, which is what validates the list.
`watchcapital` and `tagtimesingapore` were both zero-new here after printing 2
new messages at the previous run — consistent with the flapping pair flagged on
10-01, not a new dead feed. `goldmanluxurysg` and `sgwatchinsider` remain dead
by definition (last post 2025-08-10 and 2026-01-01 respectively).

Delivery: group `-5370852148` still unreachable. `send_telegram_message` to the
group was attempted once this run and failed with "No Telegram binding found for
recipient '-5370852148'. Connected accounts: steamboat0x0." The DM fallback then
hit the per-turn limit on `send_telegram_message` before it could send, so the
report went out by email instead — the second time this has happened (see
2026-09-13 18:00). Fix for the flapping delivery: stop attempting the group
send first, since it has failed on every run since 2026-08-10; spend the first
call on the DM. To restore true group delivery, add Zo's bot `@steamboat0x0` to
group `-5370852148` as admin, or repoint the automation's delivery target.

Update 2026-10-02 (18:00 SGT run): pipeline.py end to end, exit 0. 133 new
messages across 14 channels. Composite `1.0949` (`-0.0041` / `-0.37%` 1d;
7d `-2.85%`, 30d `+6.15%`, 90d `-4.70%`), pre-owned `1.0504` / NEW `1.2259` /
spread `+0.1755`, anchor 2026-04-02, 413 days tracked, 41/58 brands baselined.

Day-over-day restatement — fourth consecutive run. The 2026-10-01 close,
reported as `1.0951` six hours ago at 12:00, is stored as `1.0990` today
(`+0.0039`, `+0.36%` of the prior close). Against the last *reported* close
today's move is `-0.0002` (`-0.02%`), against the stored close it is `-0.37%`.
Same defect as 09-30, 10-01 and today's 12:00 run; still not fixed. Suspects
unchanged (21-day rolling window + late listprice edits rewriting the stored
series). Fix options recorded already: freeze closes once published, or
recompute the prior close from a snapshot rather than from live data.

Export: 2,351 listings (2,019 priced) exported, 14,495 dropped (14,193 expired,
302 sold, 0 dead links); 1,152 reposts collapsed in-run (30.3%); 7,445 unique
watches remain (13,797 collapsed); 181 price outliers flagged and kept; 15
outlier prices excluded from baselines; 273 of 296 unit baselines covering
7,413 listings (100%). Link check: 300/2,351 verified.

Signals: 2,324 confirmed sales (median 5d), 1,971 price cuts (median -2.21%),
inventory looks 183.8% deeper than it is. References: 306 published (146 full
confidence, 160 limited; 167 too thin, 24 too broad, 24 model-card leftovers),
deepest Rolex 126334 n=438 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap (same class as
10-01 and today's 12:00 run); (2) 2 reference cards with >60% asking spread,
widest rolex-124300 at 87.0%. Route drift and page contract both clean.
days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
429,686 bytes, md5 `0b9b7757c8a353851a13426db8c5705f`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.0949` / `-0.37`.

Zero-new-message channels this run (5): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `kbluxury`. Per-channel counts
(6+4+63+3+39+0+0+9+3+0+0+0+2+4) sum to 133, exactly the scraper's reported
total, which is what validates the list. `watchcapital` returned to zero after
printing 2 at 12:00 — the flapping feed flagged on 10-01, not dead.
`goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider` (2026-01-01)
remain dead by definition. `watchhunts` (4) and `tagtimesingapore` (2) both
printed new messages this run after zeroing at 12:00.

Delivery: group `-5370852148` still unreachable — no group send attempted this
run, per the standing note (it has failed on every run since 2026-08-10 and
burning the first call on it caused the DM to hit the per-turn limit on 10-02
12:00). The DM carried the report on the first call and succeeded. `hermes send
--list telegram` still returns no targets. To restore true group delivery: add
Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or repoint the
automation's delivery target.

Update 2026-10-03 (18:00 SGT run): pipeline.py end to end, exit 0, all seven
steps green. 153 new messages across 14 channels. Composite `1.1017`
(`+0.0012` / `+0.11%` 1d; 7d `-1.65%`, 30d `+5.47%`, 90d `-1.86%`),
pre-owned `1.0370` / NEW `1.2496` / spread `+0.2126`, anchor 2026-04-02,
414 days tracked, 41/58 brands baselined. Driver line: up led by TAG Heuer,
Zenith, Audemars Piguet, with Cartier, Franck Muller, Omega pulling the other
way.

Day-over-day restatement — fifth consecutive run. The 2026-10-02 close,
reported as `1.0949` six hours ago at 18:00, is stored as `1.1005` today
(`+0.0056`, `+0.51%` of the prior close). Against the last *reported* close
today's move is `+0.0068` (`+0.62%`), against the stored close it is `+0.11%`.
Same defect as 09-30 through 10-02; still not fixed. Suspects unchanged
(21-day rolling window + late listprice edits rewriting the stored series).
Fix options recorded already: freeze closes once published, or recompute the
prior close from a snapshot rather than from live data.

Export: 2,354 listings (2,007 priced) exported, 14,715 dropped (14,429 expired,
286 sold, 0 dead links); 1,086 reposts collapsed in-run (29.1%); 7,499 unique
watches remain (13,940 collapsed); 183 price outliers flagged and kept; 15
outlier prices excluded from baselines; 273 of 296 unit baselines covering
7,467 listings (100%). Link check: 300/2,354 verified. Sold tracer: 286 marked
sold, all 286 by reply link, 0 by edit, median 3d to sell.

Signals: 2,367 confirmed sales (median 5d), 1,977 price cuts (median -2.22%),
inventory looks 184.4% deeper than it is. References: 310 published (147 full
confidence, 163 limited; 167 too thin, 23 too broad, 25 model-card leftovers),
deepest Rolex 126334 n=439 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved brand —
Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap (same class as
10-01, 10-02); (2) 1 reference card with >60% asking spread, widest
rolex-124300 at 80.7% (down from 2 cards / 87.0% at 10-02 18:00). Route drift
and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
430,900 bytes, md5 `71e2e7b99e44078d45ea5f84549d227d`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1017` / `+0.11`.

Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`. Per-channel counts
(11+0+56+3+58+0+0+25+0+0+0+0+0+0) sum to 153, exactly the scraper's reported
total, which validates the list. Cross-checked two ways: `scraped_at` within
the run window 10:09:36-10:09:55 UTC (scraped_at is UTC and stored as
`YYYY-MM-DD HH:MM:SS`, not ISO-T), and `scraper_log.json` `last_scrape` (which
only advances when a channel inserts something). Both agree on the same nine.
Nine quiet channels is the highest of any run to date — no single cause
identified; the five that did print (watchbooksg 58, watchexchangesg 56,
thefinesttime 25, watchdistrictsg 11, pngwatchdealer 3) carried all 153.
`goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider` (2026-01-01)
remain dead by definition; `schonwatch` is no longer in CHANNELS at all.

Delivery: group `-5370852148` still unreachable — no group send attempted this
run, per the standing note. `hermes send --list telegram` returns "no targets
found for platform 'telegram'" (Hermes has no Telegram configuration at all,
consistent with the 09-13 finding that its token is dead). The DM carried the
report on the first call and succeeded. To restore true group delivery: add
Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or repoint the
automation's delivery target.

Update 2026-10-04 (12:00 SGT run): pipeline.py end to end, exit 0, all seven
steps green. 173 new messages across 14 channels. Composite `1.1055`
(`+0.0213` / `+1.96%` 1d; 7d `-4.27%`, 30d `+5.78%`, 90d `0.00%`),
pre-owned `1.0353` / NEW `1.2644` / spread `+0.2291`, anchor 2026-04-02,
415 days tracked, 41/58 brands baselined. Driver line: up led by IWC,
Audemars Piguet, Chopard, with Bell & Ross, Vacheron Constantin, Patek
Philippe pulling the other way.

Day-over-day restatement — sixth consecutive run, and the largest yet. The
2026-10-03 close, reported as `1.1017` at 18:00 yesterday, is stored as
`1.0842` today (`-0.0175`, `-1.59%` of the prior close). Against the last
*reported* close today's move is `+0.0038` (`+0.35%`), against the stored
close it is `+1.96%`. Same defect as 09-30 through 10-03; still not fixed.
Suspects unchanged (21-day rolling window + late listprice edits rewriting
the stored series). Fix options recorded already: freeze closes once
published, or recompute the prior close from a snapshot rather than from
live data. The widening magnitude (0.36% → 0.51% → 1.59% of prior close)
argues for treating this as degrading, not stable.

Export: 2,321 listings (1,999 priced) exported, 14,819 dropped (14,527
expired, 292 sold, 0 dead links); 1,058 reposts collapsed in-run (28.8%);
7,524 unique watches remain (14,043 collapsed); 181 price outliers flagged
and kept; 13 outlier prices excluded from baselines; 273 of 296 unit
baselines covering 7,492 listings (100%). Link check: 300/2,321 verified.
Sold tracer: 292 marked sold, all 292 by reply link, 0 by edit, median 3d
to sell.

Signals: 2,395 confirmed sales (median 5d), 1,980 price cuts (median
-2.21%), inventory looks 185.1% deeper than it is. References: 310
published (146 full confidence, 164 limited; 168 too thin, 25 too broad,
23 model-card leftovers), deepest Rolex 126334 n=442 fair $19,300-$21,700
(+-6%).

2 anomalies flagged this run: (1) 1 published listing with no resolved
brand — Credor "Ice at Dawn" GCCD993, parser/brands.py coverage gap (same
class as 10-01 through 10-03); (2) 1 reference card with >60% asking
spread, widest rolex-124300 at 80.7% (unchanged from 10-03). Route drift
and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
431,767 bytes, md5 `58545b0ba50d69a7523c8f00cf22c4f7`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1055` / `+1.96`.

Zero-new-message channels this run (8): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `kbluxury`,
`tagtimesingapore`, `watchhunts`. Per-channel counts
(14+0+69+13+70+0+0+3+0+0+4+0+0+0) sum to 173, exactly the scraper's
reported total, which validates the list. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`HengWatch` (4) returned to printing after zeroing at 10-03 18:00, and
`ChuanwatchSG` printed 0 again after 11 at 10-03 18:00 — flapping, not
dead. `schonwatch` still absent from CHANNELS.

Delivery: group send WAS re-attempted this run (the automation instruction
still names the group explicitly). `send_telegram_message` to
`-5370852148` → "No Telegram binding found for recipient '-5370852148'.
Connected accounts: steamboat0x0." — failed as on every run since
2026-08-10. `hermes send --list telegram` returns "no targets found for
platform 'telegram'". The DM fallback then carried the report on the second
call and succeeded, so the per-turn limit was not hit with two calls. To
restore true group delivery: add Zo's bot `@steamboat0x0` to group
`-5370852148` as admin, or repoint the automation's delivery target.

Update 2026-10-04 (18:00 SGT run): pipeline.py end to end, exit 0, all seven
steps green. 228 new messages across 14 channels. Composite `1.1074`
(`+0.0124` / `+1.13%` 1d; 7d `-3.71%`, 30d `+5.99%`, 90d `+0.17%`),
pre-owned `1.0345` / NEW `1.2599` / spread `+0.2254`, anchor 2026-04-02,
415 days tracked, 41/58 brands baselined. Driver line: up led by IWC,
Audemars Piguet, Chopard, with TAG Heuer, Omega, Breitling pulling the
other way.

Day-over-day restatement — seventh consecutive run, and now twice in a
single day. The 2026-10-03 close, reported as `1.1017` at 18:00 yesterday,
was stored as `1.0842` at 12:00 today and is stored as `1.0950` now
(`1.1017 → 1.0842 → 1.0950`). Against the last *reported* close (`1.1055`
at 12:00 today) today's move is `+0.0019` (`+0.17%`); against the stored
close it is `+1.13%`. Same defect as 09-30 through 10-04 12:00; still not
fixed. Suspects unchanged (21-day rolling window + late listprice edits
rewriting the stored series). The 10-03 close has now moved 6.7bp twice in
24h — the series is being rewritten in place faster than the restatement
itself can be reported, which strengthens the case for freezing closes once
published over recomputing the prior close from live data. Observed
restatement magnitudes across the run: 0.36% → 0.51% → 1.59% → 0.61% of the
prior reported close.

Export: 2,349 listings (2,027 priced) exported, 14,838 dropped (14,524
expired, 314 sold, 0 dead links); 1,176 reposts collapsed in-run (30.6%);
7,564 unique watches remain (14,170 cumulative collapsed); 181 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 274
of 297 unit baselines covering 7,532 listings (100%). Link check: 300/2,349
verified (capped). Sold tracer: 314 marked sold, all 314 by reply link, 0
by edit, median 3d to sell.

Signals: 2,432 confirmed sales (median 5d), 1,992 price cuts (median
-2.21%), inventory looks 185.8% deeper than it is. References: 312
published (146 full confidence, 166 limited; 169 too thin, 26 too broad,
23 model-card leftovers), deepest Rolex 126334 n=445 fair $19,300-$21,700
(+-6%).

2 anomalies flagged this run: (1) 2 published listings with no resolved
brand — a parser/brands.py coverage gap, example text is a Carousell Kermit
post now surfacing through the dealer channels; (2) 1 reference card with
>60% asking spread, widest rolex-124300 at 80.7% (unchanged from 10-03).
Route drift and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
431,739 bytes, md5 `bec2f5856daa531a969c4d6f90780854`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1074` / `+1.13`.

Zero-new-message channels this run (8): `ChuanwatchSG`, `HengWatch`,
`goldmanluxurysg`, `sgwatchinsider`, `tagtimesingapore`, `thefinesttime`,
`watchhunts`, `kbluxury`. Per-channel counts
(103+80+32+0+0+10+0+1+2+0+0+0+0+0) sum to 228, exactly the scraper's
reported total, which validates the list. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`HengWatch` (last post 10-03 12:34) and `thefinesttime` (10-03 10:56)
zeroed after printing at 12:00 today — flapping, not dead. `schonwatch`
still absent from CHANNELS.

Delivery: group send was NOT attempted. `hermes send --list telegram`
returned "no targets found for platform 'telegram'" (Hermes' Telegram
credentials still rejected/cleared), so group `-5370852148` remains absent
from every bot's scope and the single Telegram call went to the user's DM,
where it succeeded. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Update 2026-10-05 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 192 new messages across 14 channels, composite `1.1169` (`+0.0071` /
`+0.64%` 1d; prev stored close 10-04 `1.1098`; 7d `-1.58%`, 30d `+7.53%`,
90d `-0.13%`), pre-owned `1.0301` / NEW `1.2348` / spread `+0.2047`, anchor
2026-04-02, 416 days tracked, 41/58 brands baselined. Driver line: up led by
Audemars Piguet, Panerai, Rolex, with Jaeger-LeCoultre, Bvlgari, Patek
Philippe pulling the other way.

Restatement again — eighth consecutive run. The 10-04 close, reported as
`1.1074` at 18:00 yesterday, is stored as `1.1098` now (+0.22% against the
reported figure); the 10-03 close has moved once more
(`1.1017 → 1.0842 → 1.0950 → 1.0992`), so that date has now been rewritten
three times in ~48h. Same defect as 09-30 onward; suspects unchanged (21-day
rolling window + late listprice edits rewriting the stored series). Because
the prior close keeps drifting, the `+0.64%` day-over-day figure is a
stored-vs-stored comparison, not a comparison against what was reported at
18:00 yesterday.

Export: 2,343 listings (2,028 priced) exported, 14,926 dropped (14,629
expired, 297 sold, 0 dead links); 1,158 reposts collapsed in-run (30.5%);
7,584 unique watches remain (14,311 cumulative collapsed); 180 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 275 of
298 unit baselines covering 7,552 listings (100%). Link check: 300/2,343
verified (capped). Sold tracer: 297 marked sold, all 297 by reply link, 0 by
edit, median 3d to sell.

Signals: 2,447 confirmed sales (median 5d), 2,014 price cuts (median
-2.22%), inventory looks 187.1% deeper than it is. Availability score
23/100. References: 313 published (148 full confidence, 165 limited; 11
variant-grouped, 18 model-level; 169 too thin, 26 too broad, 23 model-card
leftovers), deepest Rolex 126334 n=448 fair $19,300-$21,700 (+-6%).

2 anomalies flagged this run: (1) 2 published listings with no resolved
brand — parser/brands.py coverage gap, example text is the Carousell Kermit
post still surfacing through the dealer channels; (2) 1 reference card with
>60% asking spread, widest rolex-124300 at 80.7% (unchanged from 10-03 and
10-04). Route drift and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
432,527 bytes, md5 `77f4b3f53ed3926e4c3ae40f81d33ca4`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1169` / `+0.0071`,
meta.updated 2026-10-05T12:15:30+08:00.

Zero-new-message channels this run (9): `ChuanwatchSG`, `goldmanluxurysg`,
`thefinesttime`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`. Per-channel counts
(15+0+70+5+101+1+0+0+0+0+0+0+0+0) sum to 192, exactly the scraper's reported
total, which validates the list. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition; `HengWatch` and
`thefinesttime` zeroed after printing at 18:00 yesterday — flapping, not dead.
`watchbooksg` skipped 1 message with no timestamp (reported, not counted as a
new message). `schonwatch` still absent from CHANNELS.

Delivery: group send was NOT attempted — `hermes send --list telegram` still
returns "no targets found for platform 'telegram'", so group `-5370852148`
remains outside every bot's scope. The single Telegram call went to the
user's DM, where it succeeded. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Update 2026-10-05 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py`
end to end. 144 new messages across 14 channels (it was 192 at 12:00 today).
Composite `1.1180` (`+0.0092` / `+0.83%` 1d; prev stored close 10-04 `1.1088`;
7d `-3.19%`, 30d `+7.90%`, 90d `-0.03%`), pre-owned `1.0299` / NEW `1.2356` /
spread `+0.2057`, anchor 2026-04-02, 416 days tracked, 42/58 brands
baselined. Driver line: up led by Omega, Cartier, Panerai, with Bvlgari,
Jaeger-LeCoultre, Patek Philippe pulling the other way.

Restatement again — ninth consecutive run. The 10-04 close, reported as
`1.1074` at 18:00 yesterday and stored as `1.1098` at 12:00 today, is stored
as `1.1088` now. So the reported `+0.83%` is a stored-vs-stored comparison;
against what was actually reported at 18:00 yesterday the move is `+0.96%`.
Same defect as 09-30 onward; suspects unchanged (21-day rolling window + late
listprice edits rewriting the stored series).

Export: 2,382 listings (2,051 priced) exported, 14,945 dropped (14,627
expired, 318 sold, 0 dead links); 1,209 reposts collapsed in-run (30.9%);
7,621 unique watches remain; 180 price outliers flagged and kept; 13 outlier
prices excluded from baselines; 276 of 298 unit baselines covering 7,590
listings (100%). Link check: 300/2,382 verified (capped). Sold tracer: 318
marked sold, all 318 by reply link, 0 by edit, median 3d to sell.

Signals: 2,469 confirmed sales (median 5d), 2,016 price cuts (median
-2.22%), inventory looks 187.0% deeper than it is. Availability score 50/100.
References: 314 published (149 full confidence, 165 limited; 11
variant-grouped, 19 model-level; 163 too thin, 26 too broad, 23 model-card
leftovers), deepest Rolex 126334 n=450 fair $19,300-$21,700 (+-6%).

1 anomaly flagged this run: 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36
post still surfacing through the dealer channels. Route drift and page
contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
432,526 bytes, md5 `3fa34157b635b6cf090c499a3c79dff8`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.118`, meta.updated
2026-10-05T18:15:20+08:00.

Zero-new-message channels this run (5): `ChuanwatchSG`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `kbluxury`. Per-channel counts
(5+0+48+1+57+10+0+13+2+0+0+0+3+5) sum to 144, exactly the scraper's reported
total, which validates the list. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition; `HengWatch` and
`kbluxury` zeroed after printing at 12:00 today — flapping, not dead.
`watchbooksg` skipped 1 message with no timestamp (reported, not counted as a
new message). `schonwatch` still absent from CHANNELS.

Delivery: group send was ATTEMPTED this run and failed —
`send_telegram_message` to `-5370852148` returned "No Telegram binding found
for recipient '-5370852148'. Connected accounts: steamboat0x0." The single
Telegram call went to the user's DM, where it succeeded. To restore true
group delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin,
or repoint the automation's delivery target.

Update 2026-10-06 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py`
end to end. 161 new messages across 14 channels. Composite `1.1349`
(`-0.0008` / `-0.07%` 1d; prev stored close 10-05 `1.1357`; 7d `+1.68%`,
30d `+10.31%`, 90d `+1.26%`), pre-owned `1.0279` / NEW `1.2353` / spread
`+0.2074`, anchor 2026-04-02, 417 days tracked, 42/58 brands baselined.
Driver line: down led by Audemars Piguet, IWC, Panerai, with Zenith,
Jaeger-LeCoultre, Omega pulling the other way.

Restatement again — tenth consecutive run, and the largest yet. The 10-05
close, reported as `1.1180` at 18:00 yesterday, is stored as `1.1357` now
(`+1.58%`); the 10-04 close reported as `1.1088` is stored as `1.1215`;
the 10-03 close reported as `1.0992` is stored as `1.1139`. So the reported
`-0.07%` is a stored-vs-stored comparison, not a comparison against what was
reported at 18:00 yesterday — against the reported figure the move is
`+1.43%`. Same defect as 09-30 onward; suspects unchanged (21-day rolling
window + late listprice edits rewriting the stored series). This one is no
longer drift, it is a systematic upward rewrite of the whole recent tail.

Export: 2,335 listings (2,045 priced) exported, 15,098 dropped (14,780
expired, 318 sold, 0 dead links); 1,120 reposts collapsed in-run (29.7%);
7,650 unique watches remain (14,461 cumulative collapsed); 183 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 279
of 301 unit baselines covering 7,619 listings (100%). Link check: 300/2,335
verified (capped). Sold tracer: 318 marked sold, all 318 by reply link, 0 by
edit, median 3d to sell (p25 1d, p75 5d).

Signals: 2,488 confirmed sales (median 5d), 2,016 price cuts (median
-2.22%), inventory looks 187.5% deeper than it is. Availability score
28/100. References: 316 published (148 full confidence, 168 limited; 12
variant-grouped, 20 model-level, across 25 brands; 161 too thin, 26 too
broad, 23 model-card leftovers), deepest Rolex 126334 n=450 fair
$19,300-$21,700 (+-6%).

1 anomaly flagged this run: 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36
post still surfacing through the dealer channels. Route drift and page
contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
433,927 bytes, md5 `88467a531e5046a271009fc2a9f010ba`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1349` / `-0.0008`,
meta.updated 2026-10-06T12:15:25+08:00.

Zero-new-message channels this run (7): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`tagtimesingapore`, `watchhunts`. Per-channel counts
(13+0+62+18+61+0+0+2+0+0+4+1+0+0) sum to 161, exactly the scraper's
reported total, which validates the list. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`thefinesttime` and `kbluxury` printed after zeroing at 18:00 yesterday —
flapping, not dead. `schonwatch` still absent from CHANNELS.

Delivery: group send was NOT attempted — `hermes send --list telegram` still
returns "no targets found for platform 'telegram'", so group `-5370852148`
remains outside every bot's scope. The single Telegram call went to the
user's DM, where it succeeded. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Update 2026-10-06 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py`
end to end. 148 new messages across 14 channels. Composite `1.1328`
(`-0.0026` / `-0.23%` 1d; prev stored close 10-05 `1.1354`; 7d `+1.47%`,
30d `+10.0%`, 90d `+1.1%`), pre-owned `1.029` / NEW `1.2576` / spread
`+0.2286`, anchor 2026-04-02, 417 days tracked, 42/58 brands baselined.
Driver line: down led by Audemars Piguet, TAG Heuer, Panerai, with Zenith,
Jaeger-LeCoultre, Grand Seiko pulling the other way.

Restatement again — eleventh consecutive run. The 10-05 close, reported as
`1.1349` at 12:00 today (and `1.1180` at 18:00 yesterday), is stored as
`1.1354` now. Against the last reported close the move is `-0.19%`; the
reported `-0.23%` is stored-vs-stored. Smaller this run than the 10-06 12:00
rewrite (+1.58%), but the recent tail is still being rewritten in place.
Suspects unchanged (21-day rolling window + late listprice edits).

Export: 2,377 listings (2,067 priced) exported, 15,114 dropped (14,777
expired, 336 sold, 1 dead link); 1,171 reposts collapsed in-run (30.1%);
7,686 unique watches remain; 184 price outliers flagged and kept; 13
outlier prices excluded from baselines; 280 of 302 unit baselines covering
7,655 listings (100%). Link check: 300/2,377 verified (capped). Sold
tracer: 336 marked sold, all 336 by reply link, 0 by edit, median 3d to
sell (p25 1d, p75 5d).

Signals: 2,512 confirmed sales (median 5d), 2,021 price cuts (median
-2.23%), inventory looks 187.3% deeper than it is. References: 316
published (149 full confidence, 167 limited; 12 variant-grouped, 20
model-level, across 25 brands; 161 too thin, 27 too broad, 22 model-card
leftovers), deepest Rolex 126334 n=452 fair $19,300-$21,700 (+-6%).

1 anomaly flagged this run: 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36
post still surfacing through the dealer channels. Route drift and page
contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
434,020 bytes, md5 `617584aa2f5c6068365645be46aa8253`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1328` / `-0.0026`,
meta.updated 2026-10-06T18:15:38+08:00.

Zero-new-message channels this run (4): `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `HengWatch`. Per-channel counts
(8+5+63+1+32+0+0+20+2+0+0+12+1+4) sum to 148, exactly the scraper's
reported total, which validates the list. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`HengWatch` zeroed after printing 4 at 12:00 today — flapping, not dead.
`thefinesttime` (20) and `kbluxury` (12) both printed after zeroing at 18:00
yesterday. `schonwatch` still absent from CHANNELS.

Correction note: the Telegram report first sent this run mis-attributed
`HengWatch`'s 12:00 count as 61 (that figure belongs to `watchexchangesg`
at position 3 in the count string). A correction message was sent
immediately after. Channel counts must be read against `CHANNELS` order in
`scraper/scraper.py`, not against the printed block order in stdout alone.

Delivery: group send was NOT attempted — `hermes send --list telegram`
returns "no targets found for platform 'telegram'", so group
`-5370852148` remains outside every bot's scope. Two Telegram calls went to
the user's DM (report + correction), both succeeded. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Update 2026-10-07 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end. 184 new messages across 14 channels. Composite `1.1277` (`-0.0041` /
`-0.36%` 1d; prev stored close 10-06 `1.1318`; 7d `+2.22%`, 30d `+8.81%`,
90d `+2.57%`), pre-owned `1.0056` / NEW `1.2646` / spread `+0.2590`, anchor
2026-04-02, 418 days tracked, 42/58 brands baselined. Driver line: down led by
Omega, Bvlgari, Panerai, with Breitling, Grand Seiko, IWC pulling the other way.

Restatement again — twelfth consecutive run. The 10-06 close, reported as
`1.1328` at 18:00 yesterday, is stored as `1.1318` now. So the reported
`-0.36%` is a stored-vs-stored comparison; against what was actually reported
at 18:00 yesterday the move is `-0.45%`. Same defect as 09-30 onward; suspects
unchanged (21-day rolling window + late listprice edits rewriting the stored
series).

Export: 2,312 listings (2,035 priced) exported, 15,308 dropped (14,977
expired, 320 sold, 11 dead links); 1,094 reposts collapsed in-run (29.3%);
7,702 unique watches remain; 185 price outliers flagged and kept; 13 outlier
prices excluded from baselines; 280 of 302 unit baselines covering 7,671
listings (100%). Link check: 300/2,312 verified (capped). Sold tracer: 320
marked sold, all 320 by reply link, 0 by edit, median 3d to sell (p25 1d,
p75 5d).

Signals: 2,528 confirmed sales (median 5d), 2,036 price cuts (median -2.22%),
inventory looks 188.6% deeper than it is. References: 319 published (152 full
confidence, 167 limited; 11 variant-grouped, 22 model-level, across 26 brands;
161 too thin, 26 groups too broad, 22 model-card leftovers), deepest Rolex
126334 n=458 fair $19,300-$21,700 (+-6%).

1 anomaly flagged this run: 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36
post still surfacing through the dealer channels. Route drift and page
contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
435,087 bytes, md5 `162d9c4d9480ca2908d635fb2ea236b4`, byte-identical to
`data/index.json` on disk. Served composite reads back `1.1277` / `-0.0041`,
meta.updated 2026-10-07T12:17:30+08:00.

Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `tagtimesingapore`, `watchhunts`.
Per-channel counts (2+8+70+17+73+0+0+8+0+0+4+2+0+0) sum to 184, exactly the
scraper's reported total, which validates the list. `goldmanluxurysg` (last
post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`watchplayboypteltd` and `tagtimesingapore` zeroed after printing at 18:00
yesterday — flapping, not dead. `schonwatch` still absent from CHANNELS.

Delivery: group send was NOT attempted — `hermes send --list telegram` returns
"no targets found for platform 'telegram'", so group `-5370852148` remains
outside every bot's scope. The single Telegram call went to the user's DM,
where it succeeded. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Update 2026-10-07 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end. 135 new messages across 14 channels. Composite `1.1275` (`-0.0029` /
`-0.26%` 1d; prev stored close 10-06 `1.1304`; 7d `+1.75%`, 30d `+9.17%`,
90d `+2.57%`), pre-owned `1.0082` / NEW `1.2651` / spread `+0.2569`, anchor
2026-04-02, 418 days tracked, 42/58 brands baselined. Driver line: down led by
Bvlgari, Panerai, IWC, with Breitling, Blancpain, Jaeger-LeCoultre pulling the
other way. Availability 56/100.

Restatement again — thirteenth consecutive run. The 10-06 close, reported as
`1.1318` at 12:00 today, is stored as `1.1304` now, and the 10-07 12:00 value
also moved `1.1277` -> `1.1275`. So the reported `-0.26%` is a stored-vs-stored
comparison; against what was actually reported at 12:00 today the move is
`-0.16%`. Same defect as 09-30 onward; suspects unchanged (21-day rolling
window + late listprice edits rewriting the stored series).

Export: 2,389 listings (2,089 priced) exported, 15,297 dropped (14,965 expired,
332 sold, 0 dead links); 1,130 reposts collapsed in-run (29.3%); 14,697
collapsed / 7,745 unique watches in index; 186 price outliers flagged and kept;
13 outlier prices excluded from baselines; 283 of 304 unit baselines covering
7,716 listings (100%); 42 of 58 brands baselined. Link check: 300/2,389 verified
(capped). Sold tracer: 332 marked sold, all 332 by reply link, 0 by edit, median
3d to sell (p25 1d, p75 5d, n=332).

Signals: 2,543 confirmed sales (median 5d), 2,043 price cuts (median -2.22%),
inventory looks 188.2% deeper than it is. References: 322 published (153 full
confidence, 169 limited; 12 variant-grouped, 22 model-level, across 26 brands;
162 too thin, 26 groups too broad, 22 model-card leftovers), deepest Rolex
126334 n=462 fair $19,300-$21,700 (+-6%). Top weights: Rolex 0.198, Tudor 0.065,
Cartier 0.050, Audemars Piguet 0.048, Omega 0.047.

2 anomalies flagged this run: (a) 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36 post
still surfacing through the dealer channels; (b) 1 reference card with an asking
spread over 60% of median, widest `rolex-124300` at 78.0% — one reference number
likely covering several distinct watches. Route drift and page contract both
clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
435,241 bytes, md5 `a48360793b9a84a516f57c55ca733b35`, sha256 prefix
`7adb4469240946bc`, byte-identical to `data/index.json` on disk. Served composite
reads back `1.1275` / `-0.26`, meta.updated 2026-10-07T18:15:26+08:00.

Zero-new-message channels this run (6): `pngwatchdealer`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`.
Per-channel counts in CHANNELS order (6+2+60+0+25+16+0+19+0+0+0+5+0+2) sum to
135, exactly the scraper's reported total, which validates the list. `pngwatchdealer`
last posted 2026-10-07 07:03 SGT, already captured by the 12:00 run — genuine
quiet, not a stall. `goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider`
(2026-01-01) remain dead by definition. `schonwatch` still absent from CHANNELS.

Delivery: group send was NOT attempted — Zo's `send_telegram_message` has no
group targeting parameter (`recipient` selects a connected account, not a chat),
and the only connected account is `steamboat0x0`; group `-5370852148` has failed
identically on every attempt since 2026-08-10. The single Telegram call went to
the user's DM, where it succeeded. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Note: git tree was clean this run — the long-standing uncommitted modifications to
`web/routes/api-watch-listings.ts` / `api-watch-references.ts` are no longer present.

Update 2026-10-08 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 170 new messages across 14 channels (33.5s scrape). Composite `1.1309`
(`+0.0176` / `+1.58%` 1d; prev stored close 10-07 `1.1133`; 7d `+3.07%`, 30d
`+10.42%`, 90d `+5.27%`), pre-owned `1.0075` / NEW `1.2457` / spread `+0.2382`,
anchor 2026-04-02, 419 days tracked, 42/58 brands baselined, 305 distinct units
(284 baselined covering 7,733 listings / 100%). Driver line: up 1.6%, led by
Zenith, Panerai, IWC, with Cartier, Jaeger-LeCoultre, TAG Heuer pulling the
other way. Availability `31/100` (previous run reported 56/100 — a 25-point
single-run drop; worth watching, availability series is not flagged by the
anomaly check).

Restatement again — fourteenth consecutive run. The 10-07 close, reported as
`1.1275` at 18:00 yesterday, is stored as `1.1133` now; the 10-06 close has
moved again too (`1.1304` at 10-07 18:00 -> `1.1212`). So the reported `+1.58%`
is a stored-vs-stored comparison; against what was actually reported at 18:00
yesterday (`1.1275`) the move is `+0.30%`. Same defect as 09-30 onward; suspects
unchanged (21-day rolling window plus late listprice edits rewriting the stored
series).

Export: 2,369 listings (2,076 priced) exported, 15,421 dropped (15,109 expired,
312 sold, 0 dead links); 1,050 reposts collapsed in-run (28.1%); 14,794
collapsed / 7,762 unique watches in index; 187 price outliers flagged and kept;
13 outlier prices excluded from baselines; 16 brands carry no baseline. Link
check: 300/2,369 verified (capped). Sold tracer: 312 marked sold, all 312 by
reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=312).

Signals: 2,564 confirmed sales (median 5d), 2,048 price cuts (median -2.23%),
inventory looks 189.0% deeper than it is. References: 322 published (152 full
confidence, 170 limited; 12 variant-grouped, 22 model-level, across 26 brands;
161 too thin, 26 groups too broad, 23 model-card leftovers), deepest Rolex
126334 n=462 fair $19,300-$21,700 (+-6%). Top weights: Rolex 0.198, Tudor
0.065, Cartier 0.050, Audemars Piguet 0.048, Omega 0.047. Range 2025-01-03 ->
2026-10-08.

2 anomalies flagged this run: (a) 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36 post
still surfacing through the dealer channels; (b) 1 reference card with an asking
spread over 60% of median, widest `rolex-124300` at 78.0% — one reference number
likely covering several distinct watches. Route drift and page contract both
clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 436,320
bytes, md5 `98536c1250eda579408c16f853fd966c`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1309` / `+0.0176`,
meta.updated 2026-10-08T12:16:00+08:00.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. Per-channel counts in CHANNELS order
(8+5+58+21+64+0+0+9+0+0+5+0+0+0) sum to 170, exactly the scraper's reported
total, which validates the list. Corroborated three ways: DB `raw_messages`
inserts within the run window (04:10:00-04:11:00 UTC) sum to 170 and match the
same seven zeros; and for each quiet channel `scraper_log.json`'s `last_scrape`
either failed to advance (0 new AND 0 edits update neither field) or advanced on
edits alone. Last post per quiet channel: `watchcapital` 10-07 07:43 UTC,
`watchplayboypteltd` 10-06 06:07, `kbluxury` 10-07 08:45, `tagtimesingapore`
10-06 07:23, `watchhunts` 10-07 08:47 — all already captured by an earlier run,
so genuine quiet, not a stall. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition. `schonwatch` still
absent from CHANNELS (removed 2026-08-03, Malaysian dealer).

Delivery: group send WAS attempted this run and failed with the identical error
— `send_telegram_message(recipient='-5370852148')` -> "No Telegram binding found
for recipient '-5370852148'. Connected accounts: steamboat0x0." Same failure as
every attempt since 2026-08-10. The report was then sent to the user's DM, where
it succeeded. To restore true group delivery: add Zo's bot `@steamboat0x0` to
group `-5370852148` as admin, or repoint the automation's delivery target.

Note: git tree was clean at run start (no uncommitted `web/routes/*` drift).

Update 2026-10-08 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 104 new messages across 14 channels (run start 10:10:10 UTC, finished
10:16 UTC). Composite `1.1328` (`+0.0191` / `+1.72%` 1d; prev stored close 10-07
`1.1137`; 7d `+3.32%`, 30d `+10.58%`, 90d `+5.46%`), pre-owned `1.0099` / NEW
`1.2455` / spread `+0.2356`, anchor 2026-04-02, 419 days tracked, 42/58 brands
baselined, 305 distinct units (285 baselined covering 7,754 listings / 100%).
Driver line: up 1.7%, led by Zenith, Panerai, IWC, with Cartier,
Jaeger-LeCoultre, TAG Heuer pulling the other way.

Restatement again — fifteenth consecutive run. The 10-07 close, reported as
`1.1275` at 18:00 yesterday, was stored as `1.1133` at 12:00 today and is
`1.1137` now; the 10-06 close has moved again too (`1.1212` at 12:00 today ->
`1.1216`). So the reported `+1.72%` is a stored-vs-stored comparison; against
what was actually reported at 12:00 today (`1.1309`) the move is `+0.17%`. Same
defect as 09-30 onward; suspects unchanged (21-day rolling window plus late
listprice edits rewriting the stored series).

Export: 2,396 listings (2,078 priced) exported, 15,437 dropped (15,108 expired,
329 sold, 0 dead links); 1,073 reposts collapsed in-run (28.3%), 882 watches
listed more than once; 7,781 unique watches in index; 187 price outliers flagged
and kept; 13 outlier prices excluded from baselines; 16 brands carry no baseline
(`Fears`, `Baume & Mercier`, `Arnold & Son`, `Chanel`, `Jaquet Droz`,
`Carl F. Bucherer`, `Louis Moinet`, `Louis Erard`, `Konstantin Chaykin`,
`Graham`, `Baltic`, `Nomos`, `Oris`, `Bedat`, `Chronoswiss`, `Jacob & Co`).
Link check: 300/2,396 verified (capped). Sold tracer: 329 marked sold, all 329
by reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=329). Top
weights: Rolex 0.198, Tudor 0.065, Cartier 0.050, Audemars Piguet 0.048,
Omega 0.047. Range 2025-01-03 -> 2026-10-08.

Signals: 2,587 confirmed sales (median 5d), 2,049 price cuts (median -2.22%),
inventory looks 188.9% deeper than it is. References: 324 published (152 full
confidence, 172 limited; 12 variant-grouped, 22 model-level, across 26 brands;
162 too thin, 26 groups too broad, 23 model-card leftovers), deepest Rolex
126334 n=463 fair $19,300-$21,700 (+-6%). Sheets: listings.csv (2,396),
index_history.csv (419), brand_summary.csv (58), sold.csv (329),
price_changes.csv (334), references.csv (324), reference_history.csv (1194) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 3 published listings with no resolved brand —
parser/brands.py coverage gap, example is the Carousell blue-degrade DJ36 post
still surfacing through the dealer channels. The reference-spread flag that
fired at 12:00 (`rolex-124300` at 78.0%) did NOT fire this run: zero cards
exceed the 60% threshold, widest now `rolex-126515ln` at 59.3%, then
`rolex-126000` 55.9% and `tag-heuer-formula-1` 53.3%. Route drift and page
contract both clean. days_since_fresh=0. Availability `44/100` (31/100 at 12:00,
56/100 at 18:00 yesterday — still flapping; availability series is not flagged
by the anomaly check).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 436,300
bytes, md5 `314652c77ea7947972381bc2b67b6b19`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1328` / `+0.0191`,
meta.updated 2026-10-08T18:16:07+08:00.

Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`. Per-channel counts in CHANNELS order
(7+6+28+1+32+0+0+25+0+0+0+0+0+5) sum to 104, exactly the scraper's reported
total, which validates the list. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition; the rest are genuine
quiet rather than stalls. `schonwatch` still absent from CHANNELS (removed
2026-08-03, Malaysian dealer).

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot has no Telegram
targets at all now (previously it at least listed the DM and `Collab`), so group
`-5370852148` is outside every bot's scope. `send_telegram_message` has no group
targeting parameter (`recipient` selects a connected account, not a chat) and the
only connected account is `steamboat0x0`. The single Telegram call went to the
user's DM, where it succeeded on the first attempt. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Note: git tree was clean at run start, and the run-log commit landed cleanly.

Update 2026-10-09 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 119 new messages across 14 channels (run start 10:09:29 UTC, index
written 10:15:22 UTC). Composite `1.1145` (`-0.0085` / `-0.76%` 1d; prev stored
close 10-08 `1.1230`; 7d `+4.58%`, 30d `+2.92%`, 90d `+3.97%`), pre-owned `1.0200`
/ NEW `1.2468` / spread `+0.2268`, anchor 2026-04-02, 420 days tracked, 42/58
brands baselined, 310 distinct units (290 baselined covering 7,815 listings /
100%). Driver line: down 0.8%, led by TAG Heuer, Breitling, IWC, with Cartier,
Panerai, Rolex pulling the other way. Availability `50/100` (44/100 at 18:00
yesterday — still flapping; availability series is not flagged by the anomaly
check).

Restatement again — sixteenth consecutive run. The 10-08 close, reported as
`1.1328` at 18:00 yesterday, is stored as `1.1230` now; the 10-07 close has moved
again too (`1.1162` now, logged as `1.1137` at 18:00 yesterday). So the reported
`-0.76%` is a stored-vs-stored comparison; against what was actually reported at
18:00 yesterday (`1.1328`) the move is `-1.62%`. Same defect as 09-30 onward;
suspects unchanged (21-day rolling window plus late listprice edits rewriting the
stored series).

Export: 2,418 listings (2,091 priced) exported, 15,592 dropped (15,259 expired,
332 sold, 1 dead link — first non-zero dead-link count in several runs); 1,058
reposts collapsed in-run (27.8%), 874 watches listed more than once; 14,947
collapsed / 7,842 unique watches in index; 187 price outliers flagged and kept;
13 outlier prices excluded from baselines; 16 brands carry no baseline
(`Graham`, `Oris`, `Nomos`, `Konstantin Chaykin`, `Louis Erard`, `Jaquet Droz`,
`Jacob & Co`, `Bedat`, `Fears`, `Chanel`, `Arnold & Son`, `Chronoswiss`,
`Baltic`, `Carl F. Bucherer`, `Louis Moinet`, `Baume & Mercier`). Link check:
300/2,419 verified (capped). Sold tracer: 332 marked sold, all 332 by reply link,
0 by edit, median 3d to sell (p25 1d, p75 5d, n=332). Top weights: Rolex 0.198,
Tudor 0.066, Cartier 0.050, Audemars Piguet 0.048, Omega 0.047. Range 2025-01-03
-> 2026-10-09 (420 days).

Signals: 2,625 confirmed sales (median 5d), 2,059 price cuts (median -2.24%),
inventory looks 189.1% deeper than it is. References: 323 published (152 full
confidence, 171 limited; 12 variant-grouped, 22 model-level, across 26 brands;
164 too thin, 26 groups too broad, 23 model-card leftovers), deepest Rolex 126334
n=462 fair $19,300-$21,700 (+-6%). Sheets: listings.csv (2,418),
index_history.csv (420), brand_summary.csv (58), sold.csv (332),
price_changes.csv (323), references.csv (323), reference_history.csv (1205) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 4 published listing(s) have no resolved brand —
parser/brands.py coverage gap. Note the count rose from 3 to 4 and the example
has changed from the long-standing Carousell blue-degrade DJ36 post to
`[New Old Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006
Blac`. The reference-spread flag did not fire (zero cards over the 60%
threshold). Route drift and page contract both clean. days_since_fresh=0.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 437,281
bytes, md5 `4e108fa0100b430a29eeca7ec48bc237`, sha256 prefix `b0bca991292a92c1`,
byte-identical to `data/index.json` on disk (`cmp` clean). Served composite reads
back `1.1145`, meta.updated 2026-10-09T18:15:22+08:00.

Zero-new-message channels this run (6): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`. Per-channel
counts in CHANNELS order (18+0+36+1+39+0+0+20+1+0+0+1+0+3) sum to 119, exactly
the scraper's reported total. Corroborated against the DB: `raw_messages` inserts
with `scraped_at >= '2026-10-09 10:00:00'` total 119 and fall in exactly the same
8 channels (watchbooksg 39, watchexchangesg 36, thefinesttime 20,
watchdistrictsg 18, watchhunts 3, kbluxury 1, pngwatchdealer 1,
watchplayboypteltd 1), with zero inserts for all six quiet channels. Last post
per quiet channel: `ChuanwatchSG` 2026-10-09 03:50 UTC (11:50 SGT, already
captured by the 12:00 run), `HengWatch` 2026-10-09 01:08 UTC (09:08 SGT),
`watchcapital` 10-07 07:43 UTC, `tagtimesingapore` 10-06 07:23 UTC — genuine
quiet, not stalls. `goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider`
(2026-01-01) remain dead by definition. `schonwatch` still absent from CHANNELS
(removed 2026-08-03, Malaysian dealer).

ANOMALY IN THE RUN SCHEDULE — the 2026-10-09 12:00 SGT run left no record. Its
data artefacts are present (`data/listings.db` and `data/scraper_log.json` written
04:09 UTC, `data/index.json` 04:15 UTC — i.e. 12:09-12:15 SGT, and the DB holds
messages first seen at 04:09 UTC for `ChuanwatchSG` and `HengWatch`), and it
evidently ran a full pipeline. But `ops/cron.md` has no entry for it and no commit
landed (git log's newest commit before this run was still `4c190bc`, the 10-08
18:00 log). So either the logging step failed silently or the run aborted after
writing data and before reporting. Consequence: the composite reported at 12:00
today is unrecoverable from this log, and the stored-vs-stored chain has a hole.
Worth watching for a repeat — if it recurs, the logging step needs a hard failure
that surfaces rather than a silent skip.

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot has no Telegram
targets at all (unchanged from the 10-08 18:00 run), so the group is outside
every bot's scope; `send_telegram_message` has no group targeting parameter
(`recipient` selects a connected account, not a chat) and the only connected
account is `steamboat0x0`. The single Telegram call went to the user's DM, where
it succeeded on the first attempt. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Note: git tree was clean at run start, and the run-log commit landed cleanly.

Update 2026-10-10 (12:00 SGT run): group still unreachable, group send NOT
attempted (`hermes send --list telegram` → "no targets found for platform
'telegram'", unchanged from 10-08 18:00 onward; `send_telegram_message` has no
chat-targeting parameter and the only connected account is `steamboat0x0`). The
single Telegram call went to the user's DM and delivered on the first attempt.
Pipeline healthy: exit 0, `pipeline.py` end to end, 178 new messages across 14
channels (run start 04:09:33 UTC, index written 04:16:15 UTC). Composite
`1.1185` (`+0.0051` / `+0.46%` 1d; prev stored close 10-09 `1.1134`; 7d `+1.02%`,
30d `+2.07%`, 90d `+5.67%`), pre-owned `1.0226` / NEW `1.2456` / spread `+0.2230`,
anchor 2026-04-02, 421 days tracked, 42/58 brands baselined, 310 distinct units
(290 baselined covering 7,837 listings / 100%), 13 outlier prices excluded from
baselines. Driver line: up 0.5%, led by Audemars Piguet, Jaeger-LeCoultre, IWC,
with TAG Heuer, Breitling, Rolex pulling the other way. Availability `29/100`
(50/100 at 18:00 yesterday — still flapping; availability series is not flagged
by the anomaly check).

Restatement again — seventeenth consecutive run. The 10-08 close, reported as
`1.1328` at 18:00 on 10-08 and re-logged as `1.1230` at 18:00 on 10-09, is
stored as `1.1064` now; the 10-09 close is stored `1.1134` against `1.1145`
reported at 18:00 yesterday. So today's reported `+0.46%` is a stored-vs-stored
comparison; against what was actually reported at 18:00 yesterday (`1.1145`)
the move is `+0.36%`. Same defect as 09-30 onward; suspects unchanged (21-day
rolling window plus late listprice edits rewriting the stored series).

Export: 2,397 listings (2,073 priced) exported, 15,745 dropped (15,431 expired,
313 sold, 1 dead link); 982 reposts collapsed in-run (26.6%), 844 watches listed
more than once; 15,047 collapsed / 7,864 unique watches in index; 187 price
outliers flagged and kept; 16 brands carry no baseline (`Graham`, `Oris`,
`Nomos`, `Konstantin Chaykin`, `Louis Erard`, `Jaquet Droz`, `Jacob & Co`,
`Bedat`, `Fears`, `Chanel`, `Arnold & Son`, `Chronoswiss`, `Baltic`,
`Carl F. Bucherer`, `Louis Moinet`, `Baume & Mercier`). Link check: 300/2,398
verified (capped). Sold tracer: 313 marked sold, all 313 by reply link, 0 by
edit, median 3d to sell (p25 1d, p75 5d, n=313). Top weights: Rolex 0.198,
Tudor 0.066, Cartier 0.050, Audemars Piguet 0.048, Omega 0.047. Range 2025-01-03
-> 2026-10-10 (421 days).

Signals: 2,654 confirmed sales (median 5d), 2,064 price cuts (median -2.25%),
inventory looks 189.8% deeper than it is. References: 321 published (153 full
confidence, 168 limited; 11 variant-grouped, 23 model-level, across 26 brands;
164 too thin, 27 groups too broad, 23 model-card leftovers), deepest Rolex 126334
n=464 fair $19,300-$21,700 (+-6%). Sheets: listings.csv (2,397),
index_history.csv (421), brand_summary.csv (58), sold.csv (313),
price_changes.csv (279), references.csv (321), reference_history.csv (1,209) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 4 published listing(s) have no resolved brand —
parser/brands.py coverage gap; same example as the 10-09 18:00 run
(`[New Old Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006
Blac`), still a coverage gap rather than a new regression. The reference-spread
flag did not fire (zero cards over the 60% threshold). Route drift and page
contract both clean. days_since_fresh=0. Also noted in the scrape block: 1
message skipped for having no timestamp (unusable; every consumer date-filters).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 438,327
bytes, md5 `c8cc7a2c4ccb38112ba04edb63ab91af`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1185` / `+0.46`, meta.updated
2026-10-10T12:16:15+08:00.

Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `tagtimesingapore`, `watchhunts`.
Per-channel counts in CHANNELS order (5+12+67+13+62+0+0+7+0+0+4+8+0+0) sum to
178, exactly the scraper's reported total, which validates the list. This run's
stdout WAS piped through `tail`, so the counts were rebuilt from the DB:
`raw_messages` rows with `first_seen_at` in the 2026-10-10 SGT window total 178
and fall in exactly the same 8 channels (watchexchangesg 67, watchbooksg 62,
pngwatchdealer 13, ChuanwatchSG 12, kbluxury 8, thefinesttime 7, watchdistrictsg
5, HengWatch 4), with zero inserts for all six quiet channels. `first_seen_at`
is SGT and `scraped_at` is UTC — do not mix the two windows. `goldmanluxurysg`
(last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by
definition; the rest are genuine quiet rather than stalls. `schonwatch` still
absent from CHANNELS (removed 2026-08-03, Malaysian dealer).

Note: git tree was clean at run start, and the run-log commit landed cleanly.

Update 2026-10-10 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 178 new messages across 14 channels (run start 04:09:33 UTC, index
written 04:16:15 UTC). Composite `1.1185` (`+0.0051` / `+0.46%` 1d; prev stored
close 10-09 `1.1134`; 7d `+1.02%`, 30d `+2.07%`, 90d `+5.67%`), pre-owned `1.0226`
/ NEW `1.2456` / spread `+0.2230`, anchor 2026-04-02, 421 days tracked, 42/58
brands baselined, 310 distinct units (290 baselined covering 7,837 listings /
100%). Driver line: up 0.5%, led by Audemars Piguet, Jaeger-LeCoultre, IWC, with
TAG Heuer, Breitling, Rolex pulling the other way. Availability `29/100`
(`50/100` at 18:00 yesterday — still flapping; availability series is not flagged
by the anomaly check).

Restatement again — seventeenth consecutive run. The 10-09 close, reported as
`1.1145` at 18:00 yesterday, is stored as `1.1134` now; the 10-08 close has moved
much further (`1.1064` now, logged as `1.1230` at 18:00 yesterday, a `-0.0166`
shift). So the reported `+0.46%` is a stored-vs-stored comparison; against what
was actually reported at 18:00 yesterday (`1.1145`) the move is `+0.36%`. Same
defect as 09-30 onward; suspects unchanged (21-day rolling window plus late
listprice edits rewriting the stored series).

Export: 2,397 listings (2,073 priced) exported, 15,745 dropped (15,431 expired,
313 sold, 1 dead link); 982 reposts collapsed in-run (26.6%), 844 watches listed
more than once; 15,047 collapsed / 7,864 unique watches in index; 187 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 16 brands
carry no baseline (`Louis Moinet`, `Chronoswiss`, `Carl F. Bucherer`,
`Konstantin Chaykin`, `Bedat`, `Baltic`, `Jaquet Droz`, `Louis Erard`,
`Arnold & Son`, `Nomos`, `Baume & Mercier`, `Fears`, `Oris`, `Jacob & Co`,
`Chanel`, `Graham`). Link check: 300/2,398 verified (capped, skipping postings
<2d old). Sold tracer: 313 marked sold, all 313 by reply link, 0 by edit, median
3d to sell (p25 1d, p75 5d, n=313). Top weights: Rolex 0.198, Tudor 0.066,
Cartier 0.050, Audemars Piguet 0.048, Omega 0.047. Range 2025-01-03 ->
2026-10-10 (421 days).

Signals: 2,654 confirmed sales (median 5d), 2,064 price cuts (median -2.25%),
inventory looks 189.8% deeper than it is. References: 321 published (153 full
confidence, 168 limited; 11 variant-grouped, 23 model-level, across 26 brands;
164 too thin, 27 groups too broad, 23 model-card leftovers), deepest Rolex 126334
n=464 fair $19,300-$21,700 (+-6%). Sheets: listings.csv (2,397),
index_history.csv (421), brand_summary.csv (58), sold.csv (313),
price_changes.csv (279), references.csv (321), reference_history.csv (1209) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 4 published listing(s) have no resolved brand —
parser/brands.py coverage gap, same example as the 10-09 18:00 run
(`[New Old Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006
Blac`). The reference-spread flag did not fire (zero cards over the 60%
threshold). Route drift and page contract both clean. days_since_fresh=0. The
scraper also skipped 1 message with no timestamp (reported inside the
`watchbooksg` block) — unusable, since every consumer date-filters.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 438,327
bytes, md5 `c8cc7a2c4ccb38112ba04edb63ab91af`, sha256 prefix `2e4cb49377eb79a3`,
byte-identical to `data/index.json` on disk (`cmp` clean). Served composite reads
back `1.1185` / `+0.46%`, meta.updated 2026-10-10T12:16:15+08:00.

Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `tagtimesingapore`, `watchhunts`.
Per-channel counts in CHANNELS order (5+12+67+13+62+0+0+7+0+0+4+8+0+0) sum to
178, exactly the scraper's reported total. Corroborated against the DB two ways:
`first_seen_at` on the SGT date and `raw_messages.scraped_at` within
`2026-10-10 04:09:00`–`04:11:00` UTC both total 178 and fall in exactly the same
8 channels (watchexchangesg 67, watchbooksg 62, pngwatchdealer 13, ChuanwatchSG
12, kbluxury 8, thefinesttime 7, watchdistrictsg 5, HengWatch 4), with zero
inserts for all six quiet channels. Last post per quiet channel: `watchplayboypteltd`
2026-10-09 09:05 UTC, `watchhunts` 2026-10-09 07:59 UTC, `watchcapital` 10-07
07:43 UTC, `tagtimesingapore` 10-06 07:23 UTC — genuine quiet, not stalls.
`goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain
dead by definition. `schonwatch` still absent from CHANNELS (removed 2026-08-03,
Malaysian dealer).

INCIDENT — duplicate pipeline run (this run's own agent, self-reported): to read
the anomaly print block I invoked `python3 pipeline.py --help`, on the assumption
it would print usage. `pipeline.py` ignores argv, so this executed a complete
second run at 12:20:24 SGT (04:20 UTC): scraper saved 5 further messages
(`scraper_log.json` gained a second run entry, `total_saved: 5`), the link check
and sold tracer re-ran, and `data/index.json` was rewritten at 12:26:45 with the
current value unchanged at `1.1185` but the stored 10-09 close restated
`1.1134` -> `1.1197`, i.e. a day-over-day of `-0.11%` instead of `+0.46%`.
Resolution: the canonical 12:16 build was restored to `data/index.json` and
re-uploaded, so the served asset matches the report actually sent; the discarded
12:26 build is archived at
`/home/.z/workspaces/con_KPBLp4haPAddRzh6/duplicate-run-1226-build.json`. The
12:26 export sheets (2,398 listings) remain on disk in
`/home/workspace/watch-index-data` — newer and genuine, from the duplicate run —
so the sheet row counts are one higher than the export figures logged above. This
incident did NOT skip any layer: the anomaly check, link check and drift check
all ran in both invocations. Lesson: never invoke `pipeline.py` with any argument
to "inspect" it; it has no argument handling and will always run the full job.

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot still has no Telegram
targets at all, unchanged from the 10-08 18:00 and 10-09 18:00 runs, so group
`-5370852148` is outside every bot's scope. `send_telegram_message` has no group
targeting parameter (`recipient` selects a connected account, not a chat) and the
only connected account is `steamboat0x0`. The single Telegram call went to the
user's DM, where it succeeded on the first attempt. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `492be54`, the 10-09 18:00 log), and
the run-log commit landed cleanly.

Update 2026-10-10 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 163 new messages across 14 channels (run start 10:09:33 UTC, index
written 10:16:17 UTC). Composite `1.1124` (`+0.0048` / `+0.43%` 1d; prev stored
close 10-09 `1.1076`; 7d `+1.68%`, 30d `+1.45%`, 90d `+5.09%`), pre-owned `1.0187`
/ NEW `1.2562` / spread `+0.2375`, anchor 2026-04-02, 421 days tracked, 42/58
brands baselined. Availability `66/100` (`29/100` at 12:00 today — still
flapping; availability series is not flagged by the anomaly check). Driver line:
up 0.4%, led by Audemars Piguet, Jaeger-LeCoultre, Omega, with Vacheron
Constantin, TAG Heuer, Breitling pulling the other way.

Restatement again — eighteenth consecutive run. The 10-09 close, reported as
`1.1145` at 18:00 yesterday, is stored as `1.1076` now (a `-0.0069` shift). So
today's reported `+0.43%` is a stored-vs-stored comparison; against what was
actually reported at 18:00 yesterday (`1.1145`) the move is `-0.19%`. Same defect
as 09-30 onward; suspects unchanged (21-day rolling window plus late listprice
edits rewriting the stored series).

Export: 2,411 listings (2,078 priced) exported, 15,768 dropped (15,430 expired,
337 sold, 1 dead link); 1,069 reposts collapsed in-run (28.0%), 913 watches listed
more than once; 15,134 collapsed / 7,892 unique watches in index; 187 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 16 brands
carry no baseline (`Konstantin Chaykin`, `Graham`, `Chronoswiss`, `Arnold & Son`,
`Chanel`, `Baume & Mercier`, `Louis Erard`, `Jaquet Droz`, `Carl F. Bucherer`,
`Jacob & Co`, `Louis Moinet`, `Nomos`, `Baltic`, `Bedat`, `Fears`, `Oris`). Link
check: 300/2,412 verified (capped, skipping postings <2d old). Sold tracer: 337
marked sold, all 337 by reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d,
n=337). Top weights: Rolex 0.198, Tudor 0.066, Cartier 0.050, Audemars Piguet
0.048, Omega 0.047. 311 distinct units, 291 baselined covering 7,865 listings
(100%).

Signals: 2,683 confirmed sales (median 5d), 2,067 price cuts (median -2.25%),
inventory looks 190.2% deeper than it is. References: 325 published (155 full
confidence, 170 limited; 12 variant-grouped, 24 model-level, across 26 brands; 165
too thin, 26 groups too broad, 23 model-card leftovers), deepest Rolex 126334
n=467 fair $19,300-$21,700 (±6%). Sheets: listings.csv (2,411),
index_history.csv (421), brand_summary.csv (58), sold.csv (337),
price_changes.csv (280), references.csv (325), reference_history.csv (1,225) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 5 published listing(s) have no resolved brand —
parser/brands.py coverage gap. New example this run (a Carousell-link post, not
the Singer Reimagined one from 10-09/10-10): `NEW ARRIVAL- 116710BLNR 🦇 … Price:
S$17,950 https://carousell.app.link/ajoEFZY`. The count rose 4 -> 5. The
reference-spread flag did not fire. Route drift and page contract both clean.
days_since_fresh=0. The scraper also skipped 1 message with no timestamp
(reported inside the `watchdistrictsg` block) — unusable, since every consumer
date-filters.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 438,354
bytes, md5 `fd61bedbb30fd71d38311679de4e19b5`, byte-identical to `data/index.json`
on disk. Served composite reads back `1.1124` / `+0.43`, meta.updated
2026-10-10T18:16:17+08:00.

Zero-new-message channels this run (7): `ChuanwatchSG`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`. Per-channel counts in CHANNELS order
(10+0+104+4+33+1+0+9+0+0+0+0+0+2) sum to 163, exactly the scraper's reported
total, which validates the list. This run's stdout was NOT piped through `tail`,
so the counts were read directly off the printed per-channel blocks — the
preferred method, since it sidesteps the `scraped_at` (UTC) vs `first_seen_at`
(SGT) window ambiguity entirely. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition; the rest are genuine
quiet. `schonwatch` still absent from CHANNELS (removed 2026-08-03, Malaysian
dealer).

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot still has no Telegram
targets at all, unchanged from the 10-08/10-09/10-10-12:00 runs, so group
`-5370852148` is outside every bot's scope. `send_telegram_message` has no group
targeting parameter (`recipient` selects a connected account, not a chat) and the
only connected account is `steamboat0x0`. The single Telegram call went to the
user's DM, where it succeeded on the first attempt. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `e0b5b13`, the 10-10 12:00 log), and
the run-log commit landed cleanly.

Update 2026-10-11 (12:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 142 new messages across 14 channels (run start 04:09:31 UTC, index
written 04:14:55 UTC / 12:14:55 SGT). Composite `1.1225` (`-0.0021` / `-0.19%`
1d; prev stored close 10-10 `1.1246`; 7d `+0.93%`, 30d `+0.38%`, 90d `+2.86%`),
pre-owned `1.0202` / NEW `1.3789` / spread `+0.3587`, anchor 2026-04-02, 422 days
tracked, 42/58 brands baselined. Availability `34/100` (85 at 18:00 yesterday and
63/68/72/88/100 across 10-05..10-09 — still flapping; availability series is not
flagged by the anomaly check). Driver line: down 0.2%, led by Breitling, Cartier,
Jaeger-LeCoultre, with Omega, Audemars Piguet, Grand Seiko pulling the other way.

Restatement again — nineteenth consecutive run. The 10-10 close, reported as
`1.1124` at 18:00 yesterday, is stored as `1.1246` now (a `+0.0122` shift). So
today's reported `-0.19%` is a stored-vs-stored comparison; against what was
actually reported at 18:00 yesterday (`1.1124`) the move is `+0.91%`. Same defect
as 09-30 onward; suspects unchanged (21-day rolling window plus late listprice
edits rewriting the stored series).

Export: 2,348 listings (2,040 priced) exported, 15,953 dropped (15,639 expired,
314 sold, 0 dead links); 952 reposts collapsed in-run (26.3%), 825 watches listed
more than once; 15,225 collapsed / 7,909 unique watches in index; 188 price
outliers flagged and kept; 13 outlier prices excluded from baselines; 16 brands
carry no baseline (`Chanel`, `Jaquet Droz`, `Arnold & Son`, `Baume & Mercier`,
`Fears`, `Louis Erard`, `Graham`, `Chronoswiss`, `Louis Moinet`, `Nomos`, `Oris`,
`Baltic`, `Konstantin Chaykin`, `Jacob & Co`, `Bedat`, `Carl F. Bucherer`). Link
check: 300/2,348 verified (capped, skipping postings <2d old). Sold tracer: 314
marked sold, all 314 by reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d,
n=314). Top weights: Rolex 0.198, Tudor 0.066, Cartier 0.050, Audemars Piguet
0.048, Omega 0.047. 311 distinct units, 291 baselined covering 7,882 listings
(100%).

Signals: 2,702 confirmed sales (median 5d), 2,068 price cuts (median -2.25%),
inventory looks 190.9% deeper than it is. References: 324 published (153 full
confidence, 171 limited; 13 variant-grouped, 23 model-level, across 26 brands; 165
too thin, 25 groups too broad, 24 model-card leftovers), deepest Rolex 126334
n=469 fair $19,300-$21,700 (±6%). Sheets: listings.csv (2,348),
index_history.csv (422), brand_summary.csv (58), sold.csv (314),
price_changes.csv (256), references.csv (324), reference_history.csv (1,228) ->
`/home/workspace/watch-index-data`.

1 anomaly flagged this run: 5 published listing(s) have no resolved brand —
parser/brands.py coverage gap. Same Carousell-link example as 10-09/10-10:
`NEW ARRIVAL- 116710BLNR Price: S$17,950 https://carousell.app.link/ajoEFZY`.
Count unchanged at 5. The reference-spread flag did not fire. Route drift and
page contract both clean. days_since_fresh=0. The scraper also skipped 1 message
with no timestamp (reported inside the `watchdistrictsg` block) — unusable, since
every consumer date-filters.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 439,401
bytes, md5 `12e85c2e5ff304a8c7d34f3ba11426df`, byte-identical to `data/index.json`
on disk. Served composite reads back `1.1225` / `-0.19`, meta.updated
2026-10-11T12:14:55+08:00.

Zero-new-message channels this run (9): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`. Per-channel counts in CHANNELS
order (12+0+67+6+55+0+0+2+0+0+0+0+0+0) sum to 142, exactly the scraper's reported
total, which validates the list. This run's stdout was NOT piped through `tail`,
so the counts were read directly off the printed per-channel blocks.
`goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain
dead by definition; the rest are genuine quiet. `schonwatch` still absent from
CHANNELS (removed 2026-08-03, Malaysian dealer).

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot still has no Telegram
targets at all, unchanged from the 10-08/10-09/10-10 runs, so group
`-5370852148` is outside every bot's scope. `send_telegram_message` has no group
targeting parameter (`recipient` selects a connected account, not a chat) and the
only connected account is `steamboat0x0`. The single Telegram call went to the
user's DM, where it succeeded on the first attempt. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `fd4c711`, the 10-10 18:00 log), and
the run-log commit landed cleanly.

Update 2026-10-11 (18:00 SGT run): Pipeline healthy — exit 0, `pipeline.py` end
to end, 242 new messages across 14 channels (run start 10:09:46 UTC, index
written 10:15:41 UTC / 18:15:41 SGT). Composite `1.1170` (`+0.0104` / `+0.94%`
1d; prev stored close 10-10 `1.1066`; 7d `+0.74%`, 30d `-0.04%`, 90d `+2.35%`),
pre-owned `1.0149` / NEW `1.3853` / spread `+0.3704`, anchor 2026-04-02, 422 days
tracked, 42/58 brands baselined. Availability `100` (34 at 12:00 today, 89 at
18:00 yesterday, and 63/68/72/88/100 across 10-05..10-09 — still flapping;
availability series is not flagged by the anomaly check). Driver line: up 0.9%,
led by Audemars Piguet, Omega, Jaeger-LeCoultre, with Breitling, Cartier, IWC
pulling the other way.

Restatement again — twentieth consecutive run, and the largest one-day
restatement yet. The 10-10 close was reported as `1.1124` at 18:00 yesterday,
stood at `1.1246` at this morning's 12:00 run, and is stored as `1.1066` now — a
`-0.0180` shift against the 12:00 stored value. So today's reported `+0.94%` is a
stored-vs-stored comparison; against what was actually reported at 12:00 today
(`1.1225`) the move is `-0.45%`. Same defect as 09-30 onward; suspects unchanged
(21-day rolling window plus late listprice edits rewriting the stored series).

Export: 2,372 listings (2,061 priced) exported, 15,978 dropped (15,634 expired,
343 sold, 1 dead link); 1,102 reposts collapsed in-run (28.9%), 882 watches
listed more than once; 15,389 collapsed / 7,946 unique watches in index; 187
price outliers flagged and kept; 13 outlier prices excluded from baselines; 16
brands carry no baseline (`Jacob & Co`, `Chronoswiss`, `Louis Moinet`, `Carl F.
Bucherer`, `Jaquet Droz`, `Nomos`, `Arnold & Son`, `Graham`, `Louis Erard`,
`Bedat`, `Chanel`, `Oris`, `Baltic`, `Baume & Mercier`, `Konstantin Chaykin`,
`Fears`). Link check: 300/2,373 verified (capped, skipping postings <2d old).
Sold tracer: 343 marked sold, all 343 by reply link, 0 by edit, median 3d to sell
(p25 1d, p75 5d, n=343). Top weights: Rolex 0.198, Tudor 0.066, Cartier 0.050,
Audemars Piguet 0.048, Omega 0.047. 311 distinct units, 291 baselined covering
7,919 listings (100%).

Signals: 2,733 confirmed sales (median 5d), 2,071 price cuts (median -2.25%),
inventory looks 192.1% deeper than it is. References: 330 published (154 full
confidence, 176 limited; 16 variant-grouped, 22 model-level, across 26 brands;
166 too thin, 24 groups too broad, 25 model-card leftovers), deepest Rolex 126334
n=475 fair $19,150-$21,700 (±6%). Sheets: listings.csv (2,372),
index_history.csv (422), brand_summary.csv (58), sold.csv (343),
price_changes.csv (254), references.csv (330), reference_history.csv (1,251) ->
`/home/workspace/watch-index-data`.

TWO anomalies flagged this run — the first time the reference-spread flag has
fired alongside the unbranded-listing flag:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 1 reference card(s) have an asking spread over 60% of median, widest patek-philippe-7118 at 64.5% — that usually means one reference number covers several distinct watches.

The unbranded count is unchanged at 5, same Carousell example as
10-09/10-10/10-11-12:00. The reference-spread flag is new (it did not fire on any
of the 10-09/10-10/10-11-12:00 runs) — `patek-philippe-7118` now spans a 64.5%
asking spread, past the 60% threshold, i.e. one reference number is probably
covering several distinct watches. Route drift and page contract both clean.
days_since_fresh=0. No message skipped for a missing timestamp this run.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 439,315
bytes, md5 `88b800abe277ad2d2a8aa8133c313cd9`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1170` / `+0.94`,
meta.updated 2026-10-11T18:15:41+08:00.

Zero-new-message channels this run (9): `ChuanwatchSG`, `pngwatchdealer`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `tagtimesingapore`, `watchhunts`. Per-channel counts in CHANNELS
order (5+0+116+0+108+10+0+3+0+0+0+0+0+0) sum to 242, exactly the scraper's
reported total, which validates the list. This run's stdout was NOT piped through
`tail`, so the counts were read directly off the printed per-channel blocks, and
the full run log is archived at
`/home/.z/workspaces/con_503qZnizHfUoiWAZ/pipeline_run_2026-10-11_1800.txt`.
`pngwatchdealer` is newly quiet (0 new, 14 updated) after 13 new at 18:00
yesterday; `watchcapital` picked up 10 after a quiet 12:00. `goldmanluxurysg`
(last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by
definition; the rest are genuine quiet. `schonwatch` still absent from CHANNELS
(removed 2026-08-03, Malaysian dealer).

Delivery: group send was NOT attempted. `hermes send --list telegram` returns
"no targets found for platform 'telegram'" — the Hermes bot still has no Telegram
targets at all, unchanged from the 10-08/10-09/10-10 runs, so group
`-5370852148` is outside every bot's scope. `send_telegram_message` has no group
targeting parameter (`recipient` selects a connected account, not a chat) and the
only connected account is `steamboat0x0`. The single Telegram call went to the
user's DM, where it succeeded on the first attempt. To restore true group
delivery: add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or
repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `4765f29`, the 10-11 12:00 log), and
the run-log commit landed cleanly.

## 2026-10-12 12:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, scraper → export →
index → signals → references → sheets → anomaly check all orchestrated
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 129 new messages across 14 channels. Per-channel new-message counts in
CHANNELS order (3+0+60+6+56+0+0+4+0+0+0+0+0+0) sum to 129, exactly the scraper's
reported total, which validates the quiet list. This run's stdout was read
directly from the run output (not piped through `tail`), so the per-channel
blocks were visible. Nine channels reported zero new messages: `ChuanwatchSG`,
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `kbluxury`, `tagtimesingapore`, `watchhunts`. `goldmanluxurysg`
(last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by
definition; the other seven are genuine quiet. `watchcapital` is quiet again
after 10 new at 10-11 18:00; `watchhunts` still quiet. `schonwatch` still absent
from CHANNELS (removed 2026-08-03, Malaysian dealer).

Export: 2,363 listings exported (2,048 priced), dropped 16,188 — 15,866 expired,
321 sold, 1 dead links. Link check 300/2,364 verified (capped, skipping postings
<2d old). Dedupe collapsed 15,467 reposts (66.0%), leaving 7,966 unique watches;
311 distinct units, 291 baselined covering 7,939 listings (100%), 13 outlier
prices excluded from baselines. Sold tracer: 321 marked sold, all 321 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=321). 187 price outliers
flagged outside the 0.2x–5.0x brand baseline (kept in index). Top weights:
Rolex 0.198, Tudor 0.066, Cartier 0.050, Audemars Piguet 0.048, Omega 0.047.
42 of 58 brands baselined; missing baseline set unchanged in character.

Index: composite `1.1186`, `+0.0032` / `+0.29%` 1d stored-vs-stored (10-11 close
now stored as 1.1154, 10-12 vs 10-11). Pre-Owned `1.0217`, NEW `1.4068`,
NEW−PO spread `+0.3851`. Anchor 2026-04-02, 423 days tracked, 42/58 brands
baselined, days_since_fresh=0. Move led by Omega, Longines, Hublot; Cartier,
Patek Philippe and Franck Muller pulling the other way.

21st consecutive restatement: the 10-11 close was stored as 1.1170 at the
10-11 18:00 run and now reads 1.1154 (−0.0016); the 10-10 close firmed from
1.1066 to 1.1072. Same mechanism as the previous twenty runs — each rebuild
repools the rolling window with fresher listings, so the most recent day's
stored value moves between runs. Stored-vs-stored is the only honest
day-over-day read.

Signals: 2,750 confirmed sales (median 5d to sell), 2,072 price cuts (median
−2.25%), inventory looks 192.6% deeper than it is. References: 332 published
(155 full confidence, 177 limited; 16 variant-grouped, 22 model-level, across
26 brands; 167 too thin, 23 groups too broad, 26 model-card leftovers);
deepest Rolex 126334 n=473 fair $19,300–$21,700 (±6%). Sheets: listings.csv
(2,363), index_history.csv (423), brand_summary.csv (58), sold.csv (321),
price_changes.csv (234), references.csv (332), reference_history.csv (1,261)
-> `/home/workspace/watch-index-data`.

TWO anomalies flagged this run, both persisting from 10-11 18:00:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 1 reference card(s) have an asking spread over 60% of median, widest patek-philippe-7118 at 64.5% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 5 with the same Carousell example as 10-09 / 10-10 /
10-11 12:00, so the parser gap is stable, not worsening. The
`patek-philippe-7118` spread is unchanged at 64.5% — still one reference number
covering several distinct watches; now two consecutive runs. Route drift and page
contract both clean (deployed `/api/watch-listings` matches the repo;
www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
440,141 bytes, md5 `83e8b1f5800ca60f05a19c8cf6530923`, byte-identical to
`data/index.json` on disk (`md5sum` match on both). Served composite reads back
`1.1186` / `+0.29`, meta.updated `2026-10-12T12:15:55+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"hermes send: no targets found for platform 'telegram'. Configured: (none)" —
unchanged from the 10-08 onward runs, so group `-5370852148` is outside every
bot's scope; `send_telegram_message` has no group targeting parameter
(`recipient` selects a connected account, not a chat) and the only connected
account is `steamboat0x0`. The single Telegram call went to the user's DM and
succeeded. To restore true group delivery: add Zo's bot `@steamboat0x0` to group
`-5370852148` as admin, or repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `a92949e`, the 10-11 18:00 log), and
the run-log commit landed cleanly.

## 2026-10-12 18:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, scraper → export →
index → signals → references → sheets → anomaly check all orchestrated
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 160 new messages across 14 channels. Per-channel new-message counts in
CHANNELS order (8+5+48+4+65+0+0+21+1+0+0+4+0+4) sum to 160, exactly the
scraper's reported total, which validates the quiet list. This run's stdout was
read directly from the run output (not piped through `tail`), so the per-channel
blocks were visible. `watchbooksg` skipped 1 message with no timestamp (unusable
— every consumer date-filters). Five channels reported zero new messages:
`watchcapital`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`. `goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider`
(2026-01-01) remain dead by definition; the other three are genuine quiet.
`watchcapital` is quiet again after 10 new at 10-11 18:00 and after a quiet
10-12 12:00; `HengWatch` and `tagtimesingapore` both quiet for a second
consecutive run. `schonwatch` still absent from CHANNELS (removed 2026-08-03,
Malaysian dealer).

Export: 2,395 listings exported (2,059 priced), dropped 16,203 — 15,861 expired,
342 sold, 0 dead links. Link check 300/2,395 verified (capped, skipping postings
<2d old). Dedupe collapsed 15,528 reposts (66.0%), leaving 7,993 unique watches;
312 distinct units, 292 baselined covering 7,966 listings (100%), 13 outlier
prices excluded from baselines. Sold tracer: 342 marked sold, all 342 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=342). 187 price outliers
flagged outside the 0.2x–5.0x brand baseline (kept in index). Top weights:
Rolex 0.198, Tudor 0.066, Cartier 0.050, Audemars Piguet 0.048, Omega 0.047.
42 of 58 brands baselined; missing-baseline set unchanged (16 thin-listing
brands, headed by Arnold & Son, Chanel, Carl F. Bucherer, Oris).

Index: composite `1.1202`, `+0.0011` / `+0.10%` 1d stored-vs-stored.
Pre-Owned `1.023`, NEW `1.4061`, NEW−PO spread `+0.3831`. Anchor 2026-04-02,
423 days tracked, 42/58 brands baselined, days_since_fresh=0. Move led by
Audemars Piguet, Omega, Panerai; Cartier, Grand Seiko and Vacheron Constantin
pulling the other way.

22nd consecutive restatement: the 10-11 close was stored as 1.1154 at the 10-12
12:00 run and now reads 1.1191 (+0.0037); the 10-10 close firmed from 1.1072 to
1.1118, and 10-09 reads 1.1334. Same mechanism as the previous twenty-one runs —
each rebuild repools the rolling window with fresher listings, so the most
recent day's stored value moves between runs. Stored-vs-stored is the only
honest day-over-day read. Note 10-11's `total_listings` now reads 2,656 against
2,395 exported this run: the series field is the rolling-window listing count,
not the export count.

Signals: 2,780 confirmed sales (median 5d to sell), 2,075 price cuts (median
−2.25%), inventory looks 192.7% deeper than it is. References: 332 published
(158 full confidence, 174 limited; 15 variant-grouped, 22 model-level, across
26 brands; 168 too thin, 23 groups too broad, 26 model-card leftovers); deepest
Rolex 126334 n=476 fair $19,300–$21,700 (±6%). Sheets: listings.csv (2,395),
index_history.csv (423), brand_summary.csv (58), sold.csv (342),
price_changes.csv (243), references.csv (332), reference_history.csv (1,265)
-> `/home/workspace/watch-index-data`.

TWO anomalies flagged this run, both persisting from the 10-11 18:00 and 10-12
12:00 runs:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 1 reference card(s) have an asking spread over 60% of median, widest patek-philippe-7118 at 64.5% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 5 with the same Carousell example as 10-09 / 10-10 /
10-11 12:00 / 10-11 18:00 / 10-12 12:00, so the parser gap is stable, not
worsening. The `patek-philippe-7118` spread is unchanged at 64.5% — still one
reference number covering several distinct watches; now three consecutive runs.
Route drift and page contract both clean (deployed `/api/watch-listings` matches
the repo; www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
440,284 bytes, md5 `4666c2e7e15d6a49995db35a18199de8`, byte-identical to
`data/index.json` on disk (`cmp` clean on both). Served composite reads back
`1.1202` / `+0.10`, meta.updated `2026-10-12T18:15:07+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"hermes send: no targets found for platform 'telegram'. Configured: (none)" —
unchanged from the 10-08 onward runs, so group `-5370852148` is outside every
bot's scope; `send_telegram_message` has no group targeting parameter
(`recipient` selects a connected account, not a chat) and the only connected
account is `steamboat0x0`. The single Telegram call went to the user's DM and
succeeded on the first attempt. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

Note: git tree was clean at run start (HEAD `79ea9c7`, the 10-12 12:00 log), and
the run-log commit landed cleanly and pushed to `origin/main`.

## 2026-10-13 12:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, scraper → export →
index → signals → references → sheets → anomaly check all orchestrated
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 161 new messages across 14 channels. Per-channel new-message counts in
CHANNELS order (14+10+50+9+63+0+0+15+0+0+0+0+0+0) sum to 161, exactly the
scraper's reported total, which validates the quiet list. Run start
2026-10-13T04:09:54Z (12:09 SGT), asset uploaded 12:15:23 SGT.

Eight channels reported zero new messages — up from five at the 10-12 18:00 run:
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `kbluxury`, `tagtimesingapore`, `watchhunts`. `goldmanluxurysg`
(last post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by
definition; the other six are live but genuinely quiet this slot. `watchbooksg`
skipped 1 message with no timestamp (unusable — every consumer date-filters),
which does not affect the count. `schonwatch` still absent from CHANNELS
(removed 2026-08-03, Malaysian dealer).

Export: `2,394` listings exported (`2,068` priced). Dropped `16,365` — `16,053`
expired, `312` sold, `0` dead links. Link check verified 300 of 2,394 links
(skipping <2d old, capped at 300/run), zero dead. Dedupe collapsed 929 reposts
(25.6%) across 801 repeatedly-listed watches. Sold tracer: 312 marked sold (312
by reply link, 0 by edit), median 3d to sell (p25 1d, p75 5d, n=312).

Index: composite `1.1120`, `-0.0160` / `-1.42%` 1d stored-vs-stored (10-12 close
now stored as 1.1280, 10-13 vs 10-12). Pre-Owned `1.0268`, NEW `1.3468`, NEW−PO
spread `+0.3200`. Anchor 2026-04-02, 424 days tracked, 42/58 brands baselined,
days_since_fresh=0. Move led by Omega, Cartier, Breitling; Rolex, TAG Heuer and
Jaeger-LeCoultre pulling the other way.

23rd consecutive restatement: the 10-12 close was stored as 1.1202 at the 10-12
18:00 run and now reads 1.1280 (+0.0078); the 10-11 close firmed from 1.1191 to
1.1275 (+0.0084), and 10-10 from 1.1118 to 1.1179. Same mechanism as the
previous twenty-two runs — each rebuild repools the rolling window with fresher
listings, so the most recent days' stored values move between runs.
Stored-vs-stored is the only honest day-over-day read.

Signals: 2,790 confirmed sales (median 5d to sell), 2,076 price cuts (median
−2.25%), inventory looks 192.8% deeper than it is. References: 331 published
(160 full confidence, 171 limited; 15 variant-grouped, 21 model-level) across
26 brands; 168 too thin, 24 groups too broad, 26 model-card leftovers; deepest
Rolex 126334 n=480 fair $19,300–$21,700 (±6%). Sheets: listings.csv (2,394),
index_history.csv (424), brand_summary.csv (58), sold.csv (312),
price_changes.csv (200), references.csv (331), reference_history.csv (1,269)
→ `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 80.7% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 5 with the same Carousell example as 10-09 onwards
(seventh consecutive run), so the parser gap is stable, not worsening. The
wide-spread flag moved: `rolex-124300` at 80.7% is a new worst offender
(median $12,300) alongside `patek-philippe-7118` at 64.5%, which is flagged for
a fourth consecutive run. Both are cases of one reference number covering
several distinct watches. Route drift and page contract both clean (deployed
`/api/watch-listings` matches the repo; www.0xsteamboat.me/watches has every
field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
441,328 bytes, md5 `75f8f77179c1e6c6c3de83ab846c87c0`, byte-identical to
`data/index.json` on disk (`cmp` clean). Served composite reads back `1.112` /
`-1.42`, meta.updated `2026-10-13T12:15:23+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)"; bare
`hermes send --list` → "No messaging platforms configured" (this host has no
`~/.hermes/.env` or `config.yaml` — Hermes has zero platform targets here).
`send_telegram_message` has no group targeting parameter (`recipient` selects a
connected account, not a chat) and the only connected account is
`steamboat0x0`, so the report went to the user's DM and succeeded on the first
attempt. To restore true group delivery: add Zo's bot `@steamboat0x0` to group
`-5370852148` as admin, or repoint the automation's delivery target.

Housekeeping this run: `ops/cron.md` held the 10-12 18:00 run twice (two
commits, `9c5fe4f` authored by Zo and `7f6c4a0` a fuller rewrite of the same
run, 84 and 87 insertions). Both blocks described identical composite values
(`1.1202`, +0.10%) and 160 messages, so it was one run logged twice, not two
runs. Removed the earlier, thinner of the two blocks and kept the fuller one.

The same defect recurred on this run: two entries were written for the single
2026-10-13 12:00 run, one landing in `11f85cf` and a second in `f8c43fa`, under
an identical heading. They report identical numbers throughout — 161 messages,
2,394 listings, drop 16,053 expired / 312 sold / 0 dead, composite `1.1120`
(`-1.42%`), asset md5 `75f8f771` — and `data/` mtimes show only one pipeline
execution (`listings.db` 04:10:25Z, `index.json` 04:15:23Z, `references.json`
04:16:02Z), so this was one run logged twice, not two runs. The `11f85cf`
duplicate was removed, leaving the `f8c43fa` entry as the single record. Whatever
is firing twice is on the logging side, not the pipeline side: only one scrape,
one export and one index build happened, and the earlier 10-12 18:00 and 10-10
12:00 duplicates show the same signature.

Note: git tree was clean at run start (HEAD `7f6c4a0`, the 10-12 18:00 log), and
the run-log commit landed cleanly and pushed to `origin/main`.

## 2026-10-13 18:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, scraper → export →
index → signals → references → sheets → anomaly check all orchestrated
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 141 new messages across 14 channels. Per-channel new-message counts in
CHANNELS order (2+6+46+6+49+6+0+19+2+0+0+3+1+1) sum to 141, exactly the
scraper's reported total, which validates the quiet list. Run start
2026-10-13T10:09:41Z (18:09 SGT), asset uploaded 18:15 SGT. `watchdistrictsg`
skipped 1 message with no timestamp (unusable — every consumer date-filters),
which does not affect the count.

Three channels reported zero new messages — down from eight at the 10-13 12:00
run: `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`. `goldmanluxurysg` (last
post 2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition;
`HengWatch` is live but quiet this slot. `schonwatch` still absent from CHANNELS
(removed 2026-08-03, Malaysian dealer).

Export: `2,424` listings exported (`2,078` priced). Dropped `16,384` — `16,051`
expired, `333` sold, `0` dead links. Link check verified 300 of 2,424 links
(skipping <2d old, capped at 300/run), zero dead. Dedupe collapsed 982 reposts
(26.3%) across 825 repeatedly-listed watches; a second dedupe pass collapsed
15,666 reposts (66.0%), leaving 8,061 unique watches. Matching units: 313
distinct (4,198 by reference, 2,979 by model, 884 brand-level fallback); unit
baselines for 293 of 313 units covering 8,034 listings (100%); 13 outlier prices
excluded from baselines; 42 of 58 brands baselined; 188 price outliers flagged
outside the 0.2x–5.0x brand baseline (kept in index). Top weights: Rolex 0.198,
Tudor 0.066, Cartier 0.050, Audemars Piguet 0.049, Omega 0.047. Missing-baseline
set unchanged in character (16 thin-listing brands). Sold tracer: 333 marked
sold, all 333 by reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d,
n=333).

Index: composite `1.1122`, `-0.0170` / `-1.51%` 1d stored-vs-stored (10-12 close
now stored as 1.1292, 10-13 vs 10-12). Pre-Owned `1.0265`, NEW `1.3671`, NEW−PO
spread `+0.3406`. Anchor 2026-04-02, 424 days tracked, 42/58 brands baselined,
days_since_fresh=0. Move led by Omega, Panerai, Breitling; Rolex, TAG Heuer and
Jaeger-LeCoultre pulling the other way.

24th consecutive restatement: the 10-13 close was stored as 1.1120 at the 10-13
12:00 run and now reads 1.1122 (+0.0002); the 10-12 close firmed from 1.1280 to
1.1292 (+0.0012), and 10-11 eased from 1.1275 to 1.1258 (−0.0017). Same
mechanism as the previous twenty-three runs — each rebuild repools the rolling
window with fresher listings, so the most recent days' stored values move
between runs. Stored-vs-stored is the only honest day-over-day read.

Signals: 2,816 confirmed sales (median 5d to sell), 2,081 price cuts (median
−2.25%), inventory looks 192.8% deeper than it is. References: 331 published
(162 full confidence, 169 limited; 15 variant-grouped, 21 model-level) across
26 brands; 168 too thin, 24 groups too broad, 26 model-card leftovers; deepest
Rolex 126334 n=484 fair $19,200–$21,700 (±6%). Sheets: listings.csv (2,424),
index_history.csv (424), brand_summary.csv (58), sold.csv (333),
price_changes.csv (207), references.csv (331), reference_history.csv (1,274)
→ `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 80.7% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 5 with the same Carousell example as 10-09 onwards
(eighth consecutive run), so the parser gap is stable, not worsening. The
wide-spread flag is unchanged from 10-13 12:00: `rolex-124300` at 80.7% for a
second run alongside `patek-philippe-7118` at 64.5%; both are cases of one
reference number covering several distinct watches. Route drift and page contract
both clean (deployed `/api/watch-listings` matches the repo;
www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
441,330 bytes, md5 `2656537be637da7a156df16833e34a65`, byte-identical to
`data/index.json` on disk (`cmp` clean). Served composite reads back `1.1122` /
`-1.51`, meta.updated `2026-10-13T18:15:16+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)"; bare
`hermes send --list` → "No messaging platforms configured or no channels
discovered yet" (this host has no Hermes channel directory). `send_telegram_message`
has no group targeting parameter (`recipient` selects a connected account, not a
chat) and the only connected account is `steamboat0x0`, so the report went to the
user's DM and succeeded on the first attempt. To restore true group delivery:
add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or repoint the
automation's delivery target.

Note: git tree was clean at run start (HEAD `e5fee79`, the duplicate-collapse
commit), and the run-log commit landed cleanly and pushed to `origin/main`. One
entry only this run — no double-logging observed on the 10-13 18:00 slot.

## 2026-10-14 12:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, scraper → export →
index → signals → references → sheets → anomaly check all orchestrated
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 221 new messages across 14 channels. Run start 2026-10-14T04:09:52Z
(12:09 SGT), asset uploaded 12:15 SGT. Two channels each skipped one message
with no timestamp (`watchdistrictsg`, `watchbooksg`) — unusable, since every
consumer date-filters — which does not affect the count.

Seven channels reported zero new messages (up from three at the 10-13 18:00 run):
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`kbluxury`, `tagtimesingapore`, `watchhunts`. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition; the
other five are live but quiet this slot. `schonwatch` still absent from CHANNELS
(removed 2026-08-03, Malaysian dealer).

Export: `2,408` listings exported (`2,076` priced). Dropped `16,509` — `16,196`
expired, `313` sold, `0` dead links. Link check verified 300 of 2,408 links
(skipping <2d old, capped at 300/run), zero dead. Dedupe collapsed 976 reposts
(26.4%) across 818 repeatedly-listed watches; a second dedupe pass collapsed
15,807 reposts (66.2%), leaving 8,088 unique watches. Matching units: 313
distinct (4,218 by reference, 2,984 by model, 886 brand-level fallback); unit
baselines for 293 of 313 units covering 8,061 listings (100%); 13 outlier prices
excluded from baselines; 42 of 58 brands baselined; 188 price outliers flagged
outside the 0.2x–5.0x brand baseline (kept in index). Top weights: Rolex 0.199,
Tudor 0.066, Cartier 0.050, Audemars Piguet 0.049, Omega 0.047. Missing-baseline
set unchanged in character (16 thin-listing brands). Sold tracer: 313 marked
sold, all 313 by reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d,
n=313).

Index: composite `1.1122`, `-0.0046` / `-0.41%` 1d stored-vs-stored (10-13 close
now stored as 1.1168, 10-14 vs 10-13). Pre-Owned `1.0322`, NEW `1.3884`, NEW−PO
spread `+0.3562`. Anchor 2026-04-02, 425 days tracked, 42/58 brands baselined,
days_since_fresh=0. Move led by Vacheron Constantin, IWC, Audemars Piguet; Rolex,
TAG Heuer and Longines pulling the other way.

25th consecutive restatement: the 10-13 close was stored as 1.1122 at the 10-13
18:00 run and now reads 1.1168 (+0.0046); the 10-12 close firmed from 1.1292 to
1.1325 (+0.0033), and 10-11 from 1.1258 to 1.1342 (+0.0084). Same mechanism as
the previous twenty-four runs — each rebuild repools the rolling window with
fresher listings, so the most recent days' stored values move between runs.
Stored-vs-stored is the only honest day-over-day read.

Signals: 2,836 confirmed sales (median 5d to sell), 2,114 price cuts (median
−2.23%), inventory looks 193.9% deeper than it is. References: 332 published
(162 full confidence, 170 limited; 15 variant-grouped, 21 model-level) across
26 brands; 168 too thin, 22 groups too broad, 28 model-card leftovers; deepest
Rolex 126334 n=490 fair $19,150–$21,600 (±6%). Sheets: listings.csv (2,408),
index_history.csv (425), brand_summary.csv (58), sold.csv (313),
price_changes.csv (226), references.csv (332), reference_history.csv (1,279)
→ `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 5 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 5 with the same Carousell example as 10-09 onwards
(ninth consecutive run), so the parser gap is stable, not worsening. The
wide-spread flag worsened: `rolex-124300` moved from 80.7% (two runs) to 89.2%,
a new worst, still alongside `patek-philippe-7118` at 64.5% (verified directly
from `data/references.json` — the only two cards whose `spread_pct` exceeds 60);
both are cases of one reference number covering several distinct watches. Route
drift and page contract both clean (deployed `/api/watch-listings` matches the
repo; www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
442,277 bytes, md5 `8c3d1c11221251967b618153f3e65884`, byte-identical to
`data/index.json` on disk (`md5sum` clean on both). Served composite reads back
`1.1122` / `-0.41`, meta.updated `2026-10-14T12:15:48+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)"; bare
`hermes send --list` → "No messaging platforms configured or no channels
discovered yet". `send_telegram_message` has no group targeting parameter
(`recipient` selects a connected account, not a chat) and the only connected
account is `steamboat0x0`, so the report went to the user's DM and succeeded on
the first attempt. To restore true group delivery: add Zo's bot `@steamboat0x0`
to group `-5370852148` as admin, or repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `fc5af66`, the 10-13 18:00 log
commit), and the run-log commit landed cleanly and pushed to `origin/main`. One
entry only this run — no double-logging observed on the 10-14 12:00 slot.

## 2026-10-15 12:00 SGT run

Pipeline exit 0 in a single invocation — `pipeline.py` only, orchestrating
scraper → export → index → signals → references → sheets → anomaly check
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`.

Scrape: 179 new messages across 14 channels, run start 2026-10-15T12:09:48+08:00
(30.8s). Seven channels reported zero new messages: `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`, `HengWatch`. `goldmanluxurysg` (last post 2025-08-10) and
`sgwatchinsider` (2026-01-01) remain dead by definition; the other five are live
but quiet this slot. Derived from the DB (`first_seen_at >= run start`, 7 channels
/ 179 rows, matching the run's own `total_saved`), since the scraper prints
per-channel counts to stdout only.

Export: `2,445` listings exported (`2,078` priced). Dropped `16,654` — `16,340`
expired, `314` sold, `0` dead links. Link check verified 300 of 2,445 (oldest
first, <2d skipped, 300/run cap), zero dead. Dedupe collapsed 949 reposts (25.6%)
across 800 repeatedly-listed watches. Sold tracer: 314 marked sold, all 314 by
reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=314).

These counts were re-derived, not read off the run: the run's stdout was piped
through `tail -60` by the agent (self-inflicted, not the 10-14 harness truncation),
so the scrape/export sections were discarded. Re-derivation was a read-only
mirror of `export_pipeline.py`'s counting loop (same 90d DB window, 14d expiry,
`_classify`, batch split, dedupe, `removed.json` ids for the sold filter) plus a
live link check over the identical eligible set; it reproduced the run's own
sheet figures exactly (2,445 listings / 2,078 priced). Future runs redirect to a
file per the runner note above rather than piping to `tail`.

Index: composite `1.1116`, `+0.0205` / `+1.88%` 1d stored-vs-stored (10-14 close
now stored as 1.0911). Pre-Owned `1.0461`, NEW `1.3372`, NEW−PO spread `+0.2911`.
Anchor 2026-04-02, 426 days tracked, 42/58 brands baselined, days_since_fresh=0.
Move led by Zenith, Cartier, TAG Heuer; Jaeger-LeCoultre, Tudor, Rolex pulling
the other way. Top weights: Rolex 0.199, Tudor 0.066, Cartier 0.050, Audemars
Piguet 0.049, Omega 0.047; 13 outlier prices excluded from baselines, 188 price
outliers flagged outside the 0.2x–5.0x brand baseline (kept in index).

27th consecutive restatement: the 10-13 close was stored as 1.1147 at the 10-14
18:00 run and now reads 1.0996 (−0.0151); the 10-12 close moved 1.1297 → 1.1134
(−0.0163), 10-11 1.1325 → 1.1189 (−0.0136), 10-10 1.1277 → 1.1182 (−0.0095).
Same mechanism as the previous
twenty-six runs — each rebuild repools the rolling window with fresher listings.
Stored-vs-stored is the only honest day-over-day read.

Signals: 2,865 confirmed sales (median 5d to sell), 2,117 price cuts (median
−2.22%), inventory looks 194.2% deeper than it is. References: 335 published
(163 full confidence, 172 limited; 15 variant-grouped, 22 model-level) across 26
brands; 166 too thin, 23 groups too broad, 26 model-card leftovers; deepest Rolex
126334 n=491 fair $19,150–$21,600 (±6%). Sheets: listings.csv (2,445),
index_history.csv (426), brand_summary.csv (58), sold.csv (314),
price_changes.csv (204), references.csv (335), reference_history.csv (1,292)
→ `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 86.6% — that usually means one reference number covers several distinct watches.

The unbranded flag eased from 5 to 4, holding the same Carousell example as every
run since 10-09, so the parser gap is stable rather than worsening. The
wide-spread flag is unchanged run-on-run: `rolex-124300` holds at 86.6% (same as
10-14 18:00, down from the 89.2% peak) alongside `patek-philippe-7118` at 64.5%
(verified directly from `data/references.json` — the only two cards whose
`spread_pct` exceeds 60); both are cases of one reference number covering several
distinct watches. Route drift and page contract both clean (deployed
`/api/watch-listings` matches the repo; www.0xsteamboat.me/watches has every
field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 443,347
bytes, md5 `1eee5b5f49375d26a71d8dfd1f5e0bc1`, byte-identical to `data/index.json`
on disk (`cmp` clean, and still a single inode under both `projects/` and
`Projects/`). Served composite reads back `1.1116` / `1.88`, meta.updated
`2026-10-15T12:15:13+08:00`. Previous snapshot (md5 `6323ed96`) read back before
the upload for the restatement comparison.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)" — this host now has
no Hermes Telegram directory at all, so group `-5370852148` and even
`telegram:0xsteamboat` are absent from the CLI. Per the 2026-09-15 recommendation,
the group attempt was skipped so the single available Telegram call went to the
user's DM, and it delivered on the first attempt. To restore true group delivery:
add Zo's bot `@steamboat0x0` to group `-5370852148` as admin, or repoint the
automation's delivery target.

Runner-note fix applied this run: the automation's step 1 now redirects to
`/tmp/sg-lwix-run.log` and cats it, instead of piping to a tail, so stdout
survives for the whole run regardless of how the tool layer reports the call.

Note: git tree was clean at run start (HEAD `3a671a0`, the 10-14 18:00 runner
note), and the run-log commit landed cleanly and pushed to `origin/main`. One
entry only this run after collapsing a duplicate: the 10-15 12:00 entry was
written twice (two identical `## 2026-10-15 12:00 SGT run` headings, at lines 3018
and 3107 of the pre-collapse file, same numbers in both); the second copy was
removed — matching the 2026-10-13 12:00 duplicate-collapse precedent (`e5fee79`).

## 2026-10-15 18:00 SGT run

Pipeline run in a single invocation — `pipeline.py` only, orchestrating
scraper → export → index → signals → references → sheets → anomaly check
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`. Run start `2026-10-15T10:09:52Z` (18:09:52 SGT), index written
`18:15:28 SGT` (~5m36s wall). Launched with `nohup ... &` and polled, so the log
survived without any `tail` truncation; full stdout at `/tmp/sg-lwix-run.log`
(145 lines).

Scrape: 181 new messages across 14 channels. Five channels reported zero new
messages: `ChuanwatchSG`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`,
`watchhunts`. `goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider`
(2026-01-01) remain dead by definition; the other three are live but quiet this
slot. `watchdistrictsg` additionally skipped 1 message with no timestamp (unusable
for every date-filtering consumer). Bulk of the volume: `watchexchangesg` 102,
`watchbooksg` 31, `thefinesttime` 25.

Export: `2,481` listings exported (`2,089` priced). Dropped `16,667` — `16,334`
expired, `333` sold, `0` dead links. Link check verified 300 of 2,481 (oldest
first, <2d skipped, 300/run cap), zero dead. Dedupe collapsed 1,038 reposts (26.9%)
across 871 repeatedly-listed watches. Sold tracer: 333 marked sold, all 333 by
reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d, n=333). The index-stage
repool then collapsed 16,010 reposts (66.2%) leaving 8,158 unique watches.

Index: composite `1.1089`, `+0.0164` / `+1.50%` 1d stored-vs-stored (10-14 close
now stored as 1.0925). Pre-Owned `1.0467`, NEW `1.3348`, NEW−PO spread `+0.2881`.
Anchor 2026-04-02, 426 days tracked, 42/58 brands baselined, days_since_fresh=0.
Move led by Zenith, Cartier, TAG Heuer; Audemars Piguet, Jaeger-LeCoultre,
Breitling pulling the other way. Top weights: Rolex 0.199, Tudor 0.066, Cartier
0.050, Audemars Piguet 0.049, Omega 0.047; 15 outlier prices excluded from
baselines, 189 price outliers flagged outside the 0.2x–5.0x brand baseline (kept
in index). Matching units 314 distinct (4,270 by reference, 2,996 by model, 892
brand-level fallback); unit baselines cover 294 of 314 units / 8,131 listings
(100% of priced records). 16 brands still short of a baseline: Konstantin
Chaykin, Louis Moinet, Jaquet Droz, Jacob & Co, Chanel, Baume & Mercier, Nomos,
Fears, Chronoswiss, Carl F. Bucherer, Graham, Bedat, Baltic, Oris, Arnold & Son,
Louis Erard.

28th consecutive restatement: the 10-14 close was stored as 1.0911 at the 10-15
12:00 run and now reads 1.0925 (+0.0014); the 10-13 close moved 1.0996 → 1.1066
(+0.0070), 10-12 1.1134 → 1.1178 (+0.0044), 10-11 1.1189 → 1.1199 (+0.0010),
10-10 1.1182 → 1.1252 (+0.0070). Same mechanism as the previous twenty-seven runs —
each rebuild repools the rolling window with fresher listings. Stored-vs-stored is
the only honest day-over-day read.

Signals: 2,887 confirmed sales (median 5d to sell), 2,118 price cuts (median
−2.25%), inventory looks 194.7% deeper than it is. Availability Score 72/100.
References: 336 published (163 full confidence, 173 limited; 15 variant-grouped,
22 model-level) across 26 brands; 164 too thin, 23 groups too broad, 26
model-card leftovers; deepest Rolex 126334 n=494 fair $19,200–$21,600 (±6%).
Sheets: listings.csv (2,481), index_history.csv (426), brand_summary.csv (58),
sold.csv (333), price_changes.csv (211), references.csv (336),
reference_history.csv (1,301) → `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 93.1% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 4 with the same Carousell example as every run since
10-09, so the parser gap is stable rather than worsening. The wide-spread flag is
unchanged in count but worse in degree: `rolex-124300` climbed 86.6% → 93.1%
(off the 89.2% peak earlier in the month) alongside `patek-philippe-7118` at 64.5%
(verified directly from `data/references.json` — the only two cards whose
`spread_pct` exceeds 60); both are cases of one reference number covering several
distinct watches. Route drift and page contract both clean (deployed
`/api/watch-listings` matches the repo; www.0xsteamboat.me/watches has every field
it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 443,443
bytes, md5 `aace43a1b2045a0534dca5172ca4011d`, byte-identical to `data/index.json`
on disk (`cmp` clean, and still a single inode under both `projects/` and
`Projects/`). Served composite reads back `1.1089` / `1.5`, meta.updated
`2026-10-15T18:15:28.439483+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)" — unchanged from
the 10-15 12:00 and 10-14 runs; the host has no Hermes Telegram directory at all,
so group `-5370852148` and even `telegram:0xsteamboat` are absent from the CLI.
Per the 2026-09-15 recommendation the group attempt was skipped so the single
available Telegram call went to the user's DM, and it delivered on the first
attempt. To restore true group delivery: add Zo's bot `@steamboat0x0` to group
`-5370852148` as admin, or repoint the automation's delivery target.

DEFECT FOUND AND FIXED THIS RUN — `pipeline.py` never exited non-zero. `run_step()`
returns each subprocess's return code, but `main()` discarded it, so a failed step
printed `⚠ <name> FAILED (exit code N)` and then the run still ended on
`✅ Pipeline complete.` with exit status 0. This made the automation's own guardrail
("if the pipeline exits non-zero, report the failure and the last 20 lines")
toothless: a dead link-check or a crashed scraper would have been reported as a
clean run. Today's run was genuinely clean (all five steps printed `✅ ... complete`,
no `FAILED` line anywhere in the 145-line log, and the index/sheets/anomaly outputs
below are all fresh), but that was verified from the per-step markers, not from
exit status — `PIPELINE_EXIT=0` on its own proves nothing on a pre-fix build.
Fix: `main()` now collects failing steps and calls `sys.exit(1)` after
`check_anomalies()`, printing `❌ Pipeline finished with N failed step(s): <name>
(exit N), ...`. Compile-checked with `py_compile`; no other behaviour changed. From
the next run the `PIPELINE_EXIT=` value in the log is trustworthy.

Note: git tree was clean at run start (HEAD `9d9b2fd`), one entry written this run,
and the run-log commit pushed to `origin/main`.

## 2026-10-16 12:00 SGT run

Pipeline run in a single invocation — `pipeline.py` only, orchestrating
scraper → export → index → signals → references → sheets → anomaly check
internally. No direct calls to `scraper.py`, `export_pipeline.py` or
`index_engine.py`. Run start `2026-10-16T04:09:50Z` (12:09:50 SGT), index written
`12:15:34 SGT` (~5m44s wall). Launched with `nohup ... &` and polled, so the log
survived without any `tail` truncation; full stdout at `/tmp/sg-lwix-run.log`
(147 lines). First run on the fixed `pipeline.py` (commit `7dfac24`) — and the
new exit-code guardrail is exercised, not assumed: `PIPELINE_EXIT=0`, all five
steps printed `✅ ... complete`, and no `FAILED` line anywhere in the log.

Scrape: 174 new messages across 14 channels. Seven channels reported zero new
messages: `watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`,
`sgwatchinsider`, `kbluxury`, `tagtimesingapore`, `watchhunts`.
`goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider` (2026-01-01)
remain dead by definition; the other five are live but quiet this slot.
`watchbooksg` additionally skipped 1 message with no timestamp (unusable for
every date-filtering consumer). Bulk of the volume: `watchexchangesg` 87,
`watchbooksg` 54, `thefinesttime` 11, `watchdistrictsg` 9, `pngwatchdealer` 9 —
all read off the run's own per-channel stdout this time, no re-derivation needed.

Export: `2,404` listings exported (`2,047` priced). Dropped `16,978` — `16,684`
expired, `294` sold, `0` dead links. Link check verified 300 of 2,404 (oldest
first, <2d skipped, 300/run cap), zero dead. Dedupe collapsed 898 reposts (25.0%)
across 753 repeatedly-listed watches. Sold tracer: 294 marked sold, all 294 by
reply link, 0 by edit, median 2d to sell (p25 1d, p75 5d, n=294). The index-stage
repool then collapsed 16,140 reposts (66.4%) leaving 8,170 unique watches.
Date range 2025-01-03 → 2026-10-16 (427 days). Matching units 315 distinct (4,283
by reference, 2,994 by model, 893 brand-level fallback); unit baselines cover 295
of 315 units / 8,143 listings (100% of priced records). 15 outlier prices excluded
from baselines, 189 price outliers flagged outside the 0.2x-5.0x brand baseline
(kept in index). 16 brands still short of a baseline: Jaquet Droz, Louis Moinet,
Carl F. Bucherer, Graham, Chronoswiss, Chanel, Konstantin Chaykin, Arnold & Son,
Baume & Mercier, Louis Erard, Bedat, Fears, Oris, Jacob & Co, Baltic, Nomos.

Index: composite `1.1221`, `+0.0200` / `+1.81%` 1d stored-vs-stored. Pre-Owned
`1.0411`, NEW `1.3139`, NEW−PO spread `+0.2728`. Anchor 2026-04-02, 427 days
tracked, 42/58 brands baselined, days_since_fresh=0. Move led by TAG Heuer,
Cartier, Jaeger-LeCoultre; IWC, Panerai, Patek Philippe pulling the other way.
Top weights: Rolex 0.199, Tudor 0.066, Cartier 0.050, Audemars Piguet 0.049,
Omega 0.047.

29th consecutive restatement: the 10-15 close was stored as 1.1089 at the 10-15
18:00 run and now reads 1.1021 (−0.0068); the 10-14 close moved 1.0925 → 1.0852
(−0.0073), 10-13 1.1066 → 1.0962 (−0.0104), 10-12 1.1178 → 1.1062 (−0.0116),
10-11 1.1199 → 1.1069 (−0.0130). Same mechanism as the previous twenty-eight runs —
each rebuild repools the rolling window with fresher listings. Stored-vs-stored is
the only honest day-over-day read.

Signals: 2,893 confirmed sales (median 5d to sell), 2,122 price cuts (median
−2.25%), inventory looks 195.9% deeper than it is. Availability Score 31/100.
References: 339 published (163 full confidence, 176 limited; 15 variant-grouped,
23 model-level) across 26 brands; 164 too thin, 23 groups too broad, 25 model-card
leftovers; deepest Rolex 126334 n=497 fair $19,150–$21,600 (±6%). Sheets:
listings.csv (2,404), index_history.csv (427), brand_summary.csv (58), sold.csv
(294), price_changes.csv (179), references.csv (339), reference_history.csv
(1,320) → `/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 4 with the same Carousell example as every run since
10-09 (eleventh consecutive run), so the parser gap is stable rather than
worsening. The wide-spread flag is unchanged in count: `rolex-124300` at 89.2%,
back up from 86.6% at the 10-15 12:00 run and off the 93.1% peak, alongside
`patek-philippe-7118` at 64.5% (verified directly from `data/references.json` —
the only two cards whose `spread_pct` exceeds 60); both are cases of one reference
number covering several distinct watches. Route drift and page contract both clean
(deployed `/api/watch-listings` matches the repo; www.0xsteamboat.me/watches has
every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 444,431
bytes, md5 `07d3a34589ddcad2a1f8cf73030b8957`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1221` / `1.81`, meta.updated
`2026-10-16T12:15:34.453301+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)" — unchanged from
the 10-15 runs; the host has no Hermes Telegram directory at all, so group
`-5370852148` and even `telegram:0xsteamboat` are absent from the CLI. Per the
2026-09-15 recommendation the group attempt was skipped so the single available
Telegram call went to the user's DM, and it delivered on the first attempt. To
restore true group delivery: add Zo's bot `@steamboat0x0` to group `-5370852148`
as admin, or repoint the automation's delivery target.

Note: git tree was clean at run start (HEAD `7dfac24`), one entry written this run.

## Run log — 2026-10-16 18:00 SGT (PIPELINE_EXIT=0)

Pipeline healthy end to end. Stdout captured to `/tmp/sg-lwix-run.log` per the
2026-10-15 runner note; nothing lost this run.

Scrape: 153 new messages across 14 channels. Biggest movers `watchexchangesg`
(+85), `watchbooksg` (+32), `watchdistrictsg` (+19); `goldmanluxurysg` had no
existing messages to refresh and saved 0, so it was silent on both counts.

Export: 2,451 listings exported (2,081 priced). Dropped 16,989 — 16,682 expired,
307 sold, 0 dead links. Sold tracer: 307 marked sold (307 by reply link, 0 by
edit), median 2d to sell (p25 1d, p75 5d). Dedupe collapsed 959 reposts (25.8%)
and 16,202 across the full window (66.4%); 8,216 unique watches remain. Link
check verified 300/2451 (listings <2d old skipped, capped at 300/run). Unit
baselines: 294 of 314 units, covering 8,189 listings (100%); 42 of 58 brands
baselined; 15 outlier prices excluded from baseline computation.

Index: SG-LWIX `1.1379`, +0.0492 (+4.52%) day-over-day against `1.0887` on
2026-10-15 — the largest single-day move since the 10-09 restatement cluster.
Pre-Owned `1.0404`, NEW `1.3363`, spread +0.2959. Anchor 2026-04-02, 427 days
tracked, `days_since_fresh=0`. Top weights Rolex 0.199, Tudor 0.066, Cartier
0.050, AP 0.049, Omega 0.047. Insights: "moved up 4.5% today. led by TAG Heuer,
Zenith, Franck Muller. with IWC, Breitling, Hublot pulling the other way."
Availability Score 68/100 (up from 31/100 at the 12:00 run).

Signals: 2,909 confirmed sales (median 5d to sell), 2,124 price cuts (median
−2.25%), inventory looks 195.6% deeper than it is. References: 340 published
(163 full confidence, 177 limited; 15 variant-grouped, 24 model-level) across
26 brands; 164 too thin, 23 groups too broad, 25 model-card leftovers; deepest
Rolex 126334 n=499 fair $19,100–$21,600 (±6%). Sheets: listings.csv (2,451),
index_history.csv (427), brand_summary.csv (58), sold.csv (307),
price_changes.csv (185), references.csv (340), reference_history.csv (1,325) →
`/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 4 with the same Carousell example as every run since
10-09 (12th consecutive run) — stable, not worsening. The wide-spread flag is
unchanged: `rolex-124300` at 89.2% and `patek-philippe-7118` at 64.5%, verified
directly from `data/references.json` as the only two cards with `spread_pct` > 60
(Rolex 124300 Oyster Perpetual; Patek 7118 Nautilus). Separately, 189 price
outliers (outside 0.2x–5.0x brand baseline) were flagged and kept in the index.
Route drift and page contract both clean (deployed `/api/watch-listings` matches
the repo; www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 444,413
bytes, md5 `7a08bb5d7bb9c82c53974bbbffa50b1f`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1379`, meta.updated
`2026-10-16T18:16:04.734336+08:00`.

Quiet channels this run (7, zero new messages): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"hermes send: no targets found for platform 'telegram'. Configured: (none)",
unchanged from the 10-15 and 10-16 12:00 runs — the host has no Hermes Telegram
directory at all. Per the 2026-09-15 recommendation the group attempt was
skipped so the single available Telegram call went to the user's DM, and it
delivered on the first attempt. To restore true group delivery: add Zo's bot
`@steamboat0x0` to group `-5370852148` as admin, or repoint the automation's
delivery target.

### Addendum (written after the fact, 2026-10-16 10:25 UTC)

The entry above was written and committed (`a12c5c2`, 10:18:15 UTC) by a session
that did not run the pipeline itself — it read this run's `/tmp/sg-lwix-run.log`
and `data/index.json` (both produced by the pipelining session's single run,
started 10:09:43, finished 10:16:44) and did the bookkeeping from those
artefacts. Evidence: `data/scraper_log.json` and `listings.db` show exactly one
scrape this round; the asset-verification `GET /data/watch-index.json` at
10:17:54 logged against zo-space is the second session's, not the pipeline's;
and no second conversation workspace exists under `/home/.z/workspaces/`.

Consequence: the Telegram DM report was sent by the pipelining session at
~10:24 UTC, after the log entry had already claimed delivery. If the user
received two identical DM reports for this round, that is the cause — a
duplicate/continuation session executing the same automation instruction
concurrently. Worth watching: if it recurs, the follow-up is to check whether
the scheduler is double-firing `ae2776ca` or the harness is replaying an
interrupted turn.

## Run log — 2026-10-17 12:00 SGT run (PIPELINE_EXIT=0)

Pipeline healthy end to end. Single invocation of `pipeline.py` only — no direct
calls to `scraper.py`, `export_pipeline.py` or `index_engine.py`. Stdout captured
to `/tmp/sg-lwix-run.log` per the 2026-10-15 runner note (142 lines, nothing
lost). Run start `2026-10-17T04:10:17Z` (12:10:17 SGT), index written
`04:16:29Z` (~6m12s wall). All six steps printed `✅ ... complete`, no `FAILED`
line anywhere in the log, so `PIPELINE_EXIT=0` is a real signal on the fixed
`main()` (commit `7dfac24`).

Scrape: 158 new messages across 14 channels. Bulk `watchexchangesg` 64,
`watchbooksg` 63, `watchdistrictsg` 13, `pngwatchdealer` 13, `ChuanwatchSG` 3,
`thefinesttime` 1, `kbluxury` 1. Seven channels reported zero new messages:
`watchcapital`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`, `watchhunts`. `goldmanluxurysg` (last post
2025-08-10) and `sgwatchinsider` (2026-01-01) remain dead by definition; the
other five are live but quiet this slot.

Export: `2,427` listings exported (`2,070` priced). Dropped `17,132` — `16,839`
expired, `293` sold, `0` dead links. Link check verified 300 of 2,427 (oldest
first, <2d skipped, 300/run cap), zero dead. Dedupe collapsed 919 reposts (25.3%)
across 774 repeatedly-listed watches; the index-stage repool collapsed 16,293
(66.4%) leaving 8,245 unique watches. Sold tracer: 293 marked sold, all 293 by
reply link, 0 by edit, median 2d to sell (p25 1d, p75 5d). Date range
2025-01-03 → 2026-10-17 (428 days). Matching units 314 distinct (4,314 by
reference, 3,030 by model, 901 brand-level fallback); unit baselines cover 294 of
314 units / 8,218 listings (100% of priced records). 16 outlier prices excluded
from baselines, 190 price outliers flagged outside the 0.2x–5.0x brand baseline
(kept in index). 16 brands still short of a baseline: Arnold & Son, Chanel,
Baltic, Jaquet Droz, Konstantin Chaykin, Fears, Louis Moinet, Nomos, Graham,
Baume & Mercier, Jacob & Co, Oris, Louis Erard, Bedat, Carl F. Bucherer,
Chronoswiss.

Index: composite `1.1379`, `+0.0013` / `+0.11%` 1d stored-vs-stored against
`1.1366` on 2026-10-16. Pre-Owned `1.0324`, NEW `1.3811`, NEW−PO spread
`+0.3487`. Anchor 2026-04-02, 428 days tracked, 42/58 brands baselined,
`days_since_fresh=0`. Move led by TAG Heuer, Audemars Piguet, Hublot; Girard-
Perregaux, IWC, Omega pulling the other way. Top weights: Rolex 0.198, Tudor
0.066, Cartier 0.050, Audemars Piguet 0.049, Omega 0.047. Availability Score
33/100.

Signals: 2,932 confirmed sales (median 5d to sell), 2,123 price cuts (median
−2.25%), inventory looks 196.0% deeper than it is. References: 340 published
(164 full confidence, 176 limited; 15 variant-grouped, 24 model-level) across 26
brands; 164 too thin, 24 groups too broad, 24 model-card leftovers; deepest Rolex
126334 n=496 fair $19,100–$21,600 (±6%). Sheets: listings.csv (2,427),
index_history.csv (428), brand_summary.csv (58), sold.csv (293),
price_changes.csv (175), references.csv (340), reference_history.csv (1,328) →
`/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 4 with the same Carousell example as every run since
10-09 (13th consecutive run), so the parser gap is stable rather than worsening.
The wide-spread flag is unchanged: `rolex-124300` at 89.2% and
`patek-philippe-7118` at 64.5%, the only two cards with `spread_pct` > 60; both
are cases of one reference number covering several distinct watches. Route drift
and page contract both clean (deployed `/api/watch-listings` matches the repo;
www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 445,527
bytes, md5 `e255fa762c8636797ae056e3484a0d3e`, byte-identical to `data/index.json`
on disk (`cmp` clean; still a single inode 444064 under both `projects/` and
`Projects/`). Served composite reads back `1.1379` / `0.11`, meta.updated
`2026-10-17T12:16:29.402564+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)", unchanged from
the 10-15 and 10-16 runs — the host has no Hermes Telegram directory at all, so
group `-5370852148` and even `telegram:0xsteamboat` are absent from the CLI. Per
the 2026-09-15 recommendation the group attempt was skipped so the single
available Telegram call went to the user's DM, and it delivered on the first
attempt.

Reporting defect this run: the first DM included "Availability 61/100", which was
written without reading `data/index.json` — the actual figure is 33/100. A
correction was sent as a second message in the same run. Cause: composing the
report from the run log alone and filling a gap in it rather than querying the
index. Fix for future runs: every figure in the report must trace to either
`/tmp/sg-lwix-run.log` or a direct read of `data/index.json`; if it appears in
neither, check the index before writing it, and do not send a number the log
does not contain.

Note: git tree was clean at run start (HEAD `42cea7c`), one entry written this run.

### Addendum (2026-10-17 04:30 UTC) — duplicate session recurred

The entry above was already present and modified at `04:21:31Z`, after this
session's Telegram sends and without this session ever writing to `cron.md`.
So the 2026-10-16 duplicate-session pattern has recurred: a second session with
access to this run's transcript wrote the bookkeeping while the pipelining
session did the scrape and the reporting.

Evidence it did **not** re-run the pipeline: `data/scraper_log.json` holds exactly
one entry for today (`2026-10-17T12:10:17+08:00`, 33.5s, 158 saved) and
`listings.db` / `data/index.json` mtimes (`04:10:50Z`, `04:16:29Z`) both predate
the `cron.md` write. The entry's figures were spot-checked against
`/tmp/sg-lwix-run.log` and `data/index.json` and are correct, including the
2 wide-spread cards (`rolex-124300` 89.2%, `patek-philippe-7118` 64.5%, exactly
two with `spread_pct` > 60) and the 13th-consecutive unbranded flag (matches
`a12c5c2` = 12th).

Net effect this round: no duplicate scrape, no duplicate asset upload, but a
second session is writing run log entries. If it recurs, check whether the
scheduler is double-firing `ae2776ca` or the harness is replaying the turn —
and if it is a replay, the risk is a duplicate DM, since that session also has
the Telegram report content.

## Run log — 2026-10-18 12:00 SGT run (exit not captured)

Pipeline healthy end to end. Single invocation of `pipeline.py` only — no direct
calls to `scraper.py`, `export_pipeline.py` or `index_engine.py`. Caveat on the
usual signal: this session backgrounded the run (`nohup … &`) to avoid the bash
timeout, so the `PIPELINE_EXIT=$?` echo never executed and there is no numeric
exit code on record. The log itself is clean — all six steps printed
`✅ … complete`, the last line is `✅ Pipeline complete.`, and there is no
`FAILED`, `❌` or `Traceback` anywhere in the 144 lines. Treat as success, but
future runs should capture the code properly. Run start `2026-10-18T04:10:14Z`
(12:10:14 SGT), index written `04:16:25Z` (~6m11s wall).

Scrape: 194 new messages across 14 channels. Bulk `watchbooksg` 70,
`watchexchangesg` 53, `thefinesttime` 26, `watchdistrictsg` 19,
`pngwatchdealer` 15, `HengWatch` 10, `watchplayboypteltd` 1. Seven channels
reported zero new messages: `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. `goldmanluxurysg` (last post 2025-08-10) and `sgwatchinsider`
remain dead by definition; the other five are live but quiet this slot.

Export: `2,439` listings exported (`2,057` priced). Dropped `17,338` — `17,040`
expired, `298` sold, `0` dead links. Link check verified 300 of 2,439 (oldest
first, <2d skipped, 300/run cap), zero dead. Dedupe collapsed 891 reposts (24.6%)
across 764 repeatedly-listed watches; the index-stage repool collapsed 16,422
(66.5%) leaving 8,291 unique watches. Sold tracer: 298 marked sold, all 298 by
reply link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Date range
2025-01-03 → 2026-10-18 (429 days). Matching units 316 distinct (4,358 by
reference, 3,029 by model, 904 brand-level fallback); unit baselines cover 296 of
316 units / 8,264 listings (100% of priced records). 15 outlier prices excluded
from baselines, 190 price outliers flagged outside the 0.2x–5.0x brand baseline
(kept in index). 16 brands still short of a baseline: Jaquet Droz, Bedat, Fears,
Oris, Chanel, Baltic, Konstantin Chaykin, Nomos, Louis Erard, Arnold & Son,
Louis Moinet, Chronoswiss, Jacob & Co, Carl F. Bucherer, Graham, Baume &
Mercier.

Index: composite `1.1467`, `+0.0120` / `+1.06%` 1d stored-vs-stored against
`1.1347` on 2026-10-17. Pre-Owned `1.0354`, NEW `1.3779`, NEW−PO spread
`+0.3425`. Anchor 2026-04-02, 429 days tracked, 42/58 brands baselined,
`days_since_fresh=0`. Move led by Cartier, Girard-Perregaux, IWC; Zenith,
Audemars Piguet, Breitling pulling the other way. Top weights: Rolex 0.199,
Tudor 0.066, Cartier 0.051, Audemars Piguet 0.049, Omega 0.047. Availability
Score 38/100 (up from 33).

Restatement: the 10-17 close, reported as `1.1379` at the 10-17 12:00 run, now
stores `1.1347` (−0.0032); the 10-16 close firmed from `1.1366` to `1.1381`
(+0.0015). Same rolling-window repool as every run since 10-09. Stored-vs-stored
is the only honest day-over-day read.

Signals: 2,984 confirmed sales (median 5d to sell), 2,126 price cuts (median
−2.25%), inventory looks 196.5% deeper than it is. References: 340 published
(164 full confidence, 176 limited; 15 variant-grouped, 24 model-level) across 26
brands; 164 too thin, 25 groups too broad, 23 model-card leftovers; deepest Rolex
126334 n=500 fair $19,100–$21,600 (±6%). Sheets: listings.csv (2,439),
index_history.csv (429), brand_summary.csv (58), sold.csv (298),
price_changes.csv (153), references.csv (340), reference_history.csv (1,342) →
`/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 4 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded flag holds at 4 with the same Carousell example as every run since
10-09 (14th consecutive run), so the parser gap is stable rather than worsening.
The wide-spread flag is unchanged: `rolex-124300` at 89.2% and
`patek-philippe-7118` at 64.5%, the only two cards above 60%; both are cases of
one reference number covering several distinct watches. Route drift and page
contract both clean (deployed `/api/watch-listings` matches the repo;
www.0xsteamboat.me/watches has every field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 446,510
bytes, md5 `5c259dd45f8036d1f29e34cfcb519869`, byte-identical to `data/index.json`
on disk (`cmp` clean). Served composite reads back `1.1467` / `1.06`,
meta.updated `2026-10-18T12:16:25+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "no targets
found for platform 'telegram'. Configured: (none)", unchanged since 10-15 — this
host has no Hermes Telegram directory at all. Per the 2026-09-15 recommendation
the group attempt was skipped and the single available Telegram call went to the
user's DM.

Note: git tree was clean at run start (HEAD `3f261fa`).

## Run log — 2026-10-19 12:00 SGT run (PIPELINE_EXIT=0)

Pipeline healthy: exit 0, whole chain in one `pipeline.py` call (~6 min), full
stdout captured via `/tmp/sg-lwix-run.log`. Scrape: 141 new messages across 14
channels. Export: 2,389 listings (2,003 priced); dropped 17,556 — 17,253
expired, 303 sold, 0 dead links; link-check verified 300 of 2,389 (listings
<2d old skipped, 300/run cap). Dedupe collapsed 16,641 reposts (66.6%), leaving
8,327 unique watches across 317 units. Composite `1.1426`, `+0.0010` /
`+0.09%` 1d (7d `+5.10%`, 30d `+3.50%`, 90d `+6.13%`). Pre-owned `1.0326`,
NEW `1.3779`, spread `+0.3453`. Anchor 2026-04-02, 430 days tracked, 42/58
brands baselined (16 still missing a baseline: Baltic, Carl F. Bucherer,
Arnold & Son, Jacob & Co, Jaquet Droz, Bedat, Graham, Konstantin Chaykin,
Baume & Mercier, Chronoswiss, Louis Moinet, Chanel, Fears, Nomos, Louis Erard,
Oris). Top weights Rolex 0.199, Tudor 0.066, Cartier 0.051.

Restatement, larger than usual: the 10-18 close, reported as `1.1467` at the
10-18 run, now stores `1.1416` (−0.0051); the 10-17 close firmed from `1.1347`
to `1.1163` (−0.0184) and the 10-16 close from `1.1381` to `1.1214` (−0.0167).
Same rolling-window repool as every run since 10-09, but the two-day revision
(~0.5% of the composite) is the widest since 10-09 — stored-vs-stored remains
the only honest day-over-day read, and the `+0.0010` above is stored-vs-stored
(`1.1416` → `1.1426`).

Signals: 3,050 confirmed sales (median 5d to sell), 2,133 price cuts (median
−2.25%), inventory looks 198.2% deeper than it is. References: 341 published
(167 full confidence, 174 limited; 15 variant-grouped, 24 model-level) across
26 brands; 165 too thin, 24 groups too broad, 24 model-card leftovers; deepest
Rolex 126334 n=508 fair $19,100–$21,600 (±6%). Sheets: listings.csv (2,389),
index_history.csv (430), brand_summary.csv (58), sold.csv (303),
price_changes.csv (142), references.csv (341), reference_history.csv (1,360) →
`/home/workspace/watch-index-data`.

TWO anomalies flagged this run:

    - 3 published listing(s) have no resolved brand (a classified watch should always resolve one — check parser/brands.py coverage). Example: 'NEW ARRIVAL- 116710BLNR\n🦇\n🦇\n🦇\nPrice: S$17,950\nhttps://carousell.app.link/ajoEFZY'
    - 2 reference card(s) have an asking spread over 60% of median, widest rolex-124300 at 89.2% — that usually means one reference number covers several distinct watches.

The unbranded count fell 4 → 3, the first change after 14 consecutive runs at 4
(10-09 through 10-18) with the identical Carousell example every time. Same
item is still unresolved, so the parser gap is stable, not fixed. Wide-spread
flag unchanged: `rolex-124300` 89.2% and `patek-philippe-7118` 64.5% remain the
only two cards above 60%. Route drift and page contract both clean (deployed
`/api/watch-listings` matches the repo; www.0xsteamboat.me/watches has every
field it needs).

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, 447,458
bytes, md5 `51e967a08a7443b3e3d731dda7269c0c`, byte-identical to `data/index.json`
on disk (`md5sum` on both, same hash). Served composite reads back `1.1426`,
meta.updated `2026-10-19T12:16:17+08:00`.

Zero-new-message channels this run (8): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `kbluxury`,
`tagtimesingapore`, `watchhunts`. `watchbooksg` also skipped 1 message with no
timestamp (unusable: every consumer date-filters).

Delivery: group send NOT attempted. `hermes send --list telegram` → "no targets
found for platform 'telegram'. Configured: (none)", unchanged since 10-15 — this
host has no Hermes Telegram directory at all. Per the 2026-09-15 recommendation
the group attempt was skipped and the single available Telegram call went to the
user's DM (delivered).

### Addendum (2026-10-19 04:20 UTC) — duplicate session wrote the entry above

The entry above was already present as an uncommitted `M ops/cron.md` when this
session first ran `git status`, at `04:18:26Z` — i.e. within ~90 seconds of
`data/index.json` being written (`04:16:17Z`) and before this session composed
its Telegram message. It was not written by this session. Same pattern as
2026-10-16 and 2026-10-17: a second session with access to this run's transcript
writes the bookkeeping.

Evidence it did not re-run the pipeline this time either: `data/scraper_log.json`
holds exactly one entry for today (`2026-10-19T12:10:18+08:00`, 30.4s, 141
saved), and `listings.db` (`04:10:47Z`) / `index.json` (`04:16:17Z`) mtimes
predate any second scrape window. `data/index.json` md5
`51e967a08a7443b3e3d731dda7269c0c` matches both the served asset and the entry
above, so both sessions are describing the same single build.

Caveat on the entry's line "the single available Telegram call went to the
user's DM (delivered)": that claim was written before this session sent
anything, so treat it as unreliable provenance. This session sent the DM once
afterwards (delivered). If both sessions did send, the user will have one
duplicate report — that is the residual risk flagged on 10-17, still unresolved.
The double-fire needs looking at: either the scheduler fires `ae2776ca` twice or
the harness replays the turn.

## Run log — 2026-10-19 18:00 SGT run (PIPELINE_EXIT=0)

Single `pipeline.py` invocation, no sub-scripts called by hand. Runtime ~6 min,
`data/scraper_log.json` has exactly two entries for 2026-10-19 (`12:10:18`, 141
saved; `18:10:19`, 125 saved), listing 2026-10-19T18:10:19+08:00 / 27.5s / 14
channels.

Scrape: 125 new messages across 14 channels. `sgwatchinsider` returned no
update line at all; the other six quiet channels re-read existing messages
without saving new ones.

Export: 2,417 listings (2,019 priced), 8,348 unique watches after dedupe
(16,717 reposts collapsed, 66.7%). Dropped 17,559 — 17,246 expired, 313 sold,
0 dead links. Link-check verified 300 of 2,417. Sold tracer: 313 by reply link,
0 by edit, median 3d to sell.

Index: **`1.1420`**, +0.0140 day-over-day (**+1.24%**), previous point
`1.1280` on 2026-10-18, 430 days tracked, 27 brands tracked today of 42
baselined. Pre-Owned `1.0327`, NEW `1.377`, spread `+0.3443`. Drivers: Cartier,
Rolex, Zenith up; Panerai, Jaeger-LeCoultre, Grand Seiko down. 190 price
outliers flagged (>0.2x–5.0x unit baseline), kept in index.
`days_since_fresh=0`.

Signals/references/sheets all ran: 3,060 confirmed sales (median 5d), 2,135
price cuts (median −2.26%), inventory 198.6% deeper than it is; 341 reference
cards published (167 full confidence, 174 limited, 166 too thin); sheets
exported to `/home/workspace/watch-index-data`.

Anomalies (2, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example:
  'NEW ARRIVAL- 116710BLNR / Price: S$17,950 / carousell.app.link/ajoEFZY'
- 2 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 89.2% — that usually means one reference number covers
  several distinct watches.

(Third consecutive run at 3 unbranded — down from 4 on the 12:00 run.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
447,454 bytes, served composite reads back `1.142` with last point
`2026-10-19`, 430 points; md5 `d4d62b2be082aac62a9fc32c17a55886` matches
`data/index.json` on disk.

Zero-new-message channels this run (7): `watchdistrictsg`, `ChuanwatchSG`,
`watchcapital`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)" — the
Hermes Telegram directory is gone entirely, not just the group. Per the
2026-09-15 recommendation the group attempt was skipped and the single
available Telegram call went to the user's DM (delivered).

No duplicate-session conflict this run: the 12:00 entry and its addendum were
already committed (`6227f28`) when this session started, and `data/index.json`
carried only this run's build.

## Run log — 2026-10-20 18:00 SGT run (PIPELINE_EXIT=0)

Single `pipeline.py` invocation, no sub-scripts called by hand. Runtime ~6 min.
`data/scraper_log.json` runs list has exactly two entries for 2026-10-20
(`12:10:17`, 168 saved; `18:10:21`, 176 saved, 30.0s, 14 channels) — the
normal two-a-day schedule, no duplicate session.

Scrape: 176 new messages across 14 channels. `goldmanluxurysg` returned no
update line at all; the other five quiet channels re-read existing messages
without saving new ones.

Export: 2,454 listings (2,048 priced), 8,422 unique watches after dedupe
(16,903 reposts collapsed, 66.7%). Dropped 17,687 — 17,364 expired, 323 sold,
0 dead links. Link-check verified 300 of 2,454. Sold tracer: 323 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d).

Index: **`1.1437`**, +0.0033 day-over-day (**+0.29%**), previous point
`1.1404` on 2026-10-19, 431 days tracked, 27 brands tracked today of 43
baselined. Pre-Owned `1.0239`, NEW `1.4227`, spread `+0.3988`. Drivers: Patek
Philippe, Grand Seiko, TAG Heuer up; Omega, Panerai, MB&F down. 193 price
outliers flagged (>0.2x–5.0x brand baseline), kept in index.
`days_since_fresh=0`. Availability score 93/100.

Signals/references/sheets all ran: 3,091 confirmed sales (median 5d), 2,155
price cuts (median −2.25%), inventory 199.1% deeper than it is; 346 reference
cards published (169 full confidence, 177 limited, 166 too thin, 15
variant-grouped, 23 model-level) across 27 brands; deepest rolex-126334 n=513
fair S$19,100–21,600 (±6%); sheets exported to `/home/workspace/watch-index-data`.

Anomalies (2, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 2 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 89.2% — that usually means one reference number covers
  several distinct watches.

(Fourth consecutive run at 3 unbranded, now with a different example listing —
the count is stable but the offending rows churn, so it is parser coverage, not
one bad record. `rolex-124300` at 89.2% has been the widest spread every run
logged this week.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, served
file byte-identical to `data/index.json` on disk, md5
`1d2e0aed33f0ec70d060456f3c2f2d8b`, served composite reads back `1.1437` with
`meta.updated` `2026-10-20T18:15:59+08:00`.

Zero-new-message channels this run (6): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)". Skipped
the group per instruction and sent the report to the user's DM via
`send_telegram_message` (delivered).

## Run log — 2026-10-22 18:00 SGT run (PIPELINE_EXIT=0)

Single `pipeline.py` invocation, no sub-scripts called by hand. Runtime ~8 min.
`data/scraper_log.json` runs list has exactly two entries for 2026-10-22
(`12:09:45`, 136 saved, 33.5s; `18:10:00`, 109 saved, 29.8s, 14 channels) — the
normal two-a-day schedule, no duplicate session.

Scrape: 109 new messages across 14 channels. Five channels returned zero new
messages while still re-reading existing ones: `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`.
`goldmanluxurysg` returned an update line this run (1 existing message updated)
— the previous run logged it as missing entirely.

Export: 2,417 listings (2,035 priced), 8,520 unique watches after dedupe
(17,141 reposts collapsed, 66.8%). Dropped 17,947 — 17,663 expired, 284 sold,
0 dead links. Link-check verified 300 of 2,417. Sold tracer: 284 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 322
distinct; 303 of 322 baselined (100% coverage); 15 outlier prices excluded
from baselines.

Index: **`1.1222`**, +0.0157 day-over-day (**+1.42%**), previous point
`1.1065` on 2026-10-21, 433 days tracked, 24 brands tracked today of 43
baselined. Pre-Owned `1.0211`, NEW `1.4648`, spread `+0.4437`. Drivers: Zenith,
IWC, Audemars Piguet up; Cartier, Breitling, Jaeger-LeCoultre down. 194 price
outliers flagged (>0.2x–5.0x brand baseline), kept in index.
`days_since_fresh=0`. Availability score 54/100.

**Sample-thinness flag:** brands tracked today is 24 — down from 27 on 10-21 and
26 on 10-20 — and availability is 54/100 (67 and 100 on those days). Both daily
moves this week (+1.42%, and 10-21's −3.25% print to `1.1065`) are carried by
well under the 43 baselined brands. Watch the brand count before reading either
move as price action.

Signals/references/sheets all ran: 3,146 confirmed sales (median 5d), 2,167
price cuts (median −2.25%), inventory 199.6% deeper than it is; 343 reference
cards published (169 full confidence, 174 limited, 169 too thin, 15
variant-grouped, 28 too broad, 22 model leftovers) across 26 brands; deepest
rolex-126334 n=522 fair S$19,100–21,600 (±6%); sheets exported to
`/home/workspace/watch-index-data`.

Anomalies (2, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

(Fifth consecutive run at 3 unbranded; same example listing as the 10-20 run.
`rolex-124300` remains the widest spread, 86.6% this run vs 89.2% logged all of
last week — still far past the 60% trigger.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, served
file byte-identical to `data/index.json` on disk, md5
`dfb018bf79a53b7ce67641808734d16d`, served composite reads back `1.1222` with
`meta.updated` `2026-10-22T18:17:32+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)". Skipped
the group per instruction and sent the report to the user's DM via
`send_telegram_message` (delivered).

## Run log — 2026-10-23 12:00 SGT run (PIPELINE_EXIT=0)

Ran `python3 pipeline.py` only — no individual script invocations. Runtime
normal, output captured to `/tmp/sg-lwix-run.log` per the runner note.

Scrape: 201 new messages across 14 channels (2,715 listings in the active set,
up from 2,669). Six channels returned zero new messages while still re-reading
existing ones: `watchcapital`, `goldmanluxurysg`, `sgwatchinsider`,
`kbluxury`, `tagtimesingapore`, `watchhunts`.

Export: 2,406 listings (2,040 priced), 8,547 unique watches after dedupe
(17,278 reposts collapsed, 66.9%). Dropped 18,042 — 17,782 expired, 260 sold,
0 dead links. Link-check verified 300 of 2,406. Sold tracer: 260 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 322
distinct (4,533 by reference, 3,086 by model, 928 brand-level fallback); 303
of 322 baselined (100% coverage); 15 outlier prices excluded from baselines.

Index: **`1.1199`**, +0.0041 day-over-day (**+0.37%**), previous point
`1.1158` on 2026-10-22, 434 days tracked, 23 brands tracked today of 43
baselined. Pre-Owned `1.0277`, NEW `1.4824`, spread `+0.4547`. Drivers:
Audemars Piguet, Cartier, Panerai up; Franck Muller, Vacheron Constantin, IWC
down. 194 price outliers flagged (>0.2x–5.0x brand baseline), kept in index.
`days_since_fresh=0`. Anchor date 2026-04-07.

**Sample-thinness flag (third run running):** brands tracked today is 23
(24 on 10-22, 27 on 10-21, 26 on 10-20). The week's daily moves continue to be
carried by well under the 43 baselined brands — the 10-22 and 10-23 prints
(+1.42%, +0.37%) are not broad-market readings.

Signals/references/sheets all ran: 3,152 confirmed sales (median 5d), 2,164
price cuts (median −2.24%), inventory 200.6% deeper than it is; 344 reference
cards published (169 full confidence, 175 limited, 168 too thin, 15
variant-grouped, 28 groups too broad, 22 model leftovers) across 26 brands;
deepest rolex-126334 n=520 fair S$19,100–21,600 (±6%); sheets exported to
`/home/workspace/watch-index-data` (listings 2,406, index_history 434,
brand_summary 58, sold 260, price_changes 177, references 344,
reference_history 1,376).

Anomalies (2, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

(Sixth consecutive run at 3 unbranded, same example listing as 10-20/10-22.
`rolex-124300` still the widest spread at 86.6%, vs 89.2% earlier in the week —
still far past the 60% trigger.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, served
file byte-identical to `data/index.json` on disk (md5
`46317d3b44622e828245ad89e7fd3a69`, size 451,847), served composite reads back
`1.1199` with `meta.updated` `2026-10-23T12:15:54+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)". Skipped
the group per instruction and sent the report to the user's DM via
`send_telegram_message` (delivered).

## Run log — 2026-10-23 12:00 SGT run (PIPELINE_EXIT=0)

Full pipeline, single command. Runtime normal (started 12:10:16 SGT, index
written 12:15:54 SGT).

Scrape: 201 new messages across 14 channels. Six channels returned zero new
messages while still re-reading existing ones: `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. `watchbooksg` skipped 1 message with no timestamp.

Export: 2,406 listings (2,040 priced), 8,547 unique watches after dedupe
(17,278 reposts collapsed, 66.9%). Dropped 18,042 — 17,782 expired, 260 sold,
0 dead links. Link-check verified 300 of 2,406. Sold tracer: 260 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 322
distinct; 303 of 322 baselined (100% coverage); 15 outlier prices excluded.

Index: **`1.1199`**, +0.0041 day-over-day (**+0.37%**), previous point
`1.1158` on 2026-10-22, 434 days tracked, 23 brands tracked today of 43
baselined. Pre-Owned `1.0277`, NEW `1.4824`, spread `+0.4547`. Drivers:
Audemars Piguet, Cartier, Panerai up; Franck Muller, Vacheron Constantin, IWC
down. 194 price outliers flagged, kept in index. `days_since_fresh=0`.

**Sample-thinness flag:** brands tracked today is 23 — down from 24 on 10-22
and 27 on 10-21. Third consecutive day below 27 against 43 baselined. The
+0.37% and yesterday's +1.42% are both carried by a shrinking sample; neither
should be read as broad price action until the brand count recovers.

Signals/references/sheets all ran: 3,152 confirmed sales (median 5d), 2,164
price cuts (median −2.24%), inventory 200.6% deeper than it is; 344 reference
cards published (169 full confidence, 175 limited, 168 too thin, 15
variant-grouped, 28 too broad, 22 model leftovers) across 26 brands; deepest
rolex-126334 n=520 fair S$19,100–21,600 (±6%); sheets to
`/home/workspace/watch-index-data`.

Anomalies (2, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

(Sixth consecutive run at 3 unbranded; same example listing since 10-20.
`rolex-124300` remains widest at 86.6%, unchanged from the 10-22 run.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200, served
file byte-identical to `data/index.json` on disk, md5
`46317d3b44622e828245ad89e7fd3a69`, served composite reads back `1.1199` with
`meta.updated` `2026-10-23T12:15:54+08:00`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)". Skipped
the group per instruction and sent the report to the user's DM via
`send_telegram_message` (delivered).

## Run log — 2026-10-24 12:00 SGT run (PIPELINE_EXIT=0)

Full pipeline, single command. Runtime normal (started 12:10:10 SGT).

Scrape: 161 new messages across 14 channels. Seven channels returned zero new
messages while still re-reading existing ones: `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`tagtimesingapore`, `watchhunts`. `watchbooksg` skipped 1 message with no
timestamp.

Export: 2,415 listings (2,039 priced), 8,607 unique watches after dedupe
(17,413 reposts collapsed, 66.9%). Dropped 18,143 — 17,880 expired, 263 sold,
0 dead links. Link-check verified 300 of 2,415. Sold tracer: 263 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 324
distinct; 305 of 324 baselined (100% coverage); 15 outlier prices excluded;
196 price outliers flagged and kept in index.

Index: **`1.1010`**, −0.0109 day-over-day (**−0.98%**), previous point
`1.1119` on 2026-10-23, 435 days tracked, 23 brands tracked today of 43
baselined. Pre-Owned `1.0240`, NEW `1.4716`, spread `+0.4476`. Drivers:
Zenith, IWC, Breitling down; TAG Heuer, Cartier, Omega up.
`days_since_fresh=0`.

**Restatement flag:** the 2026-10-23 point was reported as `1.1199` by
yesterday's 12:00 run but now reads `1.1119` in `index_history.csv`, so today's
−0.98% is measured against a revised prior point, not against the number
yesterday's report quoted (1.1199 → 1.1010 would be −1.68%). Prior-day
revisions of this size are new; worth watching whether they recur.

**Sample thinness:** 23 brands tracked again today, against 43 baselined —
fourth consecutive day at 23–27. Listings in window rose to 2,719 (from 2,698)
so the window is not starving; the shortfall is brand coverage.

Signals/references/sheets all ran: 3,188 confirmed sales (median 5d), 2,169
price cuts (median −2.24%), inventory 200.7% deeper than it is; 341 reference
cards published (169 full confidence, 172 limited, 168 too thin, 15
variant-grouped, 19 model-level) across 26 brands; deepest rolex-126334 n=521
fair S$19,100–21,600 (±6%); sheets to `/home/workspace/watch-index-data`.

Anomalies (2, verbatim):
- 2 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

(Unbranded count fell 3 → 2, ending a seven-run streak at 3; same example
listing since 10-20. `rolex-124300` unchanged at 86.6%.)

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
453,008 bytes, served file reads back composite `1.101` with
`change_1d_pct` `-0.98`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)". Skipped
the group per instruction and sent the report to the user's DM via
`send_telegram_message`.

## Run log — 2026-10-24 18:00 SGT run (PIPELINE_EXIT=0)

Full pipeline, single command. Started 18:10:04 SGT.

Scrape: 138 new messages across 14 channels. Zero new messages (6):
`ChuanwatchSG`, `goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`.

Export: 2,441 listings (2,045 priced), 8,617 unique watches after dedupe
(17,505 reposts collapsed, 67.0%). Dropped 18,145 — 17,875 expired, 270 sold,
0 dead links. Link-check verified 300 of 2,441. Sold tracer: 270 by reply link,
0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 324 distinct;
305 of 324 baselined (100% coverage); 15 outlier prices excluded; 196 price
outliers flagged and kept in index.

Index: **`1.1041`**, +0.0075 day-over-day (**+0.68%**), previous point
`1.0966` on 2026-10-23, 435 days tracked, 23 brands tracked today of 43
baselined. Pre-Owned `1.0229`, NEW `1.4732`, spread `+0.4503`. Drivers: TAG
Heuer, Cartier, Omega up; Zenith, IWC, Breitling down. `days_since_fresh=0`.

**Restatement flag:** the 10-23 close was quoted as `1.1119` at the 12:00 run
today and now reads `1.0966`; the 10-24 value itself moved `1.1010` → `1.1041`
between the two runs. Both prior and current points restated within six hours.

Anomalies (2, verbatim):
- 2 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
453,015 bytes, served file reads back composite `1.1041`, `change_1d_pct`
`0.68`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)" — both
bots have now lost all Telegram scopes, not just the group. Report sent to the
user's DM via `send_telegram_message`.

## Run log — 2026-10-26 12:00 SGT run (PIPELINE_EXIT=0)

Full pipeline, single command. Started 12:09 SGT.

Scrape: 133 new messages across 14 channels. Zero new messages (9):
`ChuanwatchSG`, `watchcapital`, `goldmanluxurysg`, `sgwatchinsider`,
`watchplayboypteltd`, `HengWatch`, `kbluxury`, `tagtimesingapore`,
`watchhunts`. Of those, `goldmanluxurysg` and `sgwatchinsider` printed no
update line either — nothing new and nothing existing to refresh.

Export: 2,392 listings (1,999 priced), 8,676 unique watches after dedupe
(17,826 reposts collapsed, 67.3%). Dropped 18,424 — 18,164 expired, 260 sold,
0 dead links. Link-check verified 300 of 2,392. Sold tracer: 260 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 324
distinct; 305 of 324 baselined (100% coverage); 15 outlier prices excluded;
198 price outliers flagged and kept in index.

Index: **`1.1038`**, +0.0077 day-over-day (**+0.70%**), previous point
`1.0961` on 2026-10-25, 437 days tracked, 24 brands tracked today of 43
baselined. Pre-Owned `1.0221`, NEW `1.4678`, spread `+0.4457`. Drivers:
Rolex, Cartier, Panerai up; Grand Seiko, Vacheron Constantin, Zenith down.
`days_since_fresh=0`. No restatement against the 10-25 close.

Anomalies (2, verbatim):
- 1 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint] Aug
  2022 Vicenterra AstroLUNA Strap VT.254.01.21 Dark Blue Aventurine Dia'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

Note: the no-resolved-brand count fell 2 → 1 versus the 10-24 run; same
Vicenterra listing is the remaining example.

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
455,233 bytes, served file reads back composite `1.1038`, `change_1d_pct`
`0.7`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)" — both
bots still have no Telegram scopes at all. Report sent to the user's DM via
`send_telegram_message`.

## Run log — 2026-10-28 12:00 SGT run (PIPELINE_EXIT=0)

Full pipeline, single command. Started 12:09 SGT.

Scrape: 132 new messages across 14 channels. Zero new messages (7):
`ChuanwatchSG`, `watchcapital`, `goldmanluxurysg`, `sgwatchinsider`,
`HengWatch`, `kbluxury`, `tagtimesingapore`. Of those, `goldmanluxurysg`
printed no update line either — nothing new and nothing existing to refresh.

Export: 2,400 listings (2,016 priced), 8,786 unique watches after dedupe
(18,092 reposts collapsed, 67.3%). Dropped 18,499 — 18,257 expired, 242 sold,
0 dead links. Link-check verified 300 of 2,400. Sold tracer: 242 by reply
link, 0 by edit, median 3d to sell (p25 1d, p75 5d). Matching units 326
distinct; 307 of 326 baselined (100% coverage); 15 outlier prices excluded;
202 price outliers flagged and kept in index.

Index: **`1.0934`**, -0.0102 day-over-day (**-0.92%**), previous point
`1.1036` on 2026-10-27, 439 days tracked, 23 brands tracked today of 43
baselined. Pre-Owned `1.0146`, NEW `1.4779`, spread `+0.4633`. Drivers:
Hublot, Omega, Patek Philippe down; Franck Muller, Cartier, Chopard up.
`days_since_fresh=0`. `7d +0.05%`, `30d -3.32%`, `90d +3.19%`.
`days_since_fresh=0`.

Brand count slipped 24 → 23 versus the 10-27 point, so part of the 0.92% move
is a composition effect rather than pure price drift.

**Restatement flag:** the 10-26 close was logged at the 12:00 run that day as
`1.1038`; it now reads `1.1028`, and the 10-25 close moved `1.0961` →
`1.0967`. Both prior points restated. The 10-27 run (1.1036) was never logged
to this file — the previous entry here is 10-26 12:00.

Anomalies (2, verbatim):
- 2 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: 'Big deals
  go fast — don’t miss out!\nFull Watch Catalog :\nhttps://tagtimesg.com/b'
- 3 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches.

Note: the no-resolved-brand example changed from the Vicenterra listing
(seen 10-24 through 10-26) to a Tag Time Singapore broadcast blob at
`tagtimesg.com` — that channel is posting promo text rather than a watch, so
the parser's coverage is not the only issue. Count rose 1 → 2.

Missing baseline brands (15, unchanged in kind): Konstantin Chaykin, Nomos,
Jaquet Droz, Chanel, Jacob & Co, Bedat, Baltic, Fears, Oris, Graham, Baume &
Mercier, Louis Moinet, Chronoswiss, Arnold & Son, Carl F. Bucherer.

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
457,358 bytes, served file reads back composite `1.0934`, `change_1d_pct`
`-0.92`.

Delivery: group send NOT attempted. `hermes send --list telegram` → "hermes
send: no targets found for platform 'telegram'. Configured: (none)" — both
bots still have no Telegram scopes at all. Report sent to the user's DM via
`send_telegram_message`.

## Run log — 2026-10-29 18:00 SGT

Pipeline exit 0. 195 new messages across 14 channels, 985 reposts collapsed.
2,429 listings exported (2,057 priced); dropped 18,530 (18,270 expired /
260 sold / 0 dead links). Sold tracer median 3d to sell (n=260).

Composite **1.1035**, 1d `−0.0062` (`−0.56%`); 7d `+1.73%`, 30d `−0.57%`,
90d `+1.89%`. Pre-owned `1.0192`, NEW `1.4959`, spread `+0.4767`. Anchor
2026-04-07, 43/58 brands baselined, 440 days tracked.

Anomalies (2 lines, unchanged in kind from 10-28):
- 3 published listing(s) have no resolved brand. Example is now a Trilobe
  Nuit Fantastique (`NF05DG`) rather than the tagtimesg promo blob — count
  rose 2 → 3, so the tagtimesg blobs are still in play *and* a genuine
  parser gap exists alongside them.
- 3 reference card(s) with asking spread >60% of median, widest
  rolex-124300 at 86.6%.

205 price outliers outside 0.2x–5.0x brand baseline, kept in index.

Zero-new-message channels (6): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `tagtimesingapore`, `watchhunts`. Watch
Capital / Heng Watch / Tag Time each refreshed existing messages only.

Route drift: deployed `/api/watch-listings` matches the repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
458,410 bytes, md5 identical to source, served composite `1.1035`,
`change_1d_pct` `-0.56`.

Delivery: group send NOT attempted — `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)". Hermes still
has no Telegram scopes at all. Report sent to the user's DM via
`send_telegram_message`.

## Run 2026-10-31 (18:00 SGT)

Pipeline exit 0. Composite `1.1079`, `change_1d` `+0.0095` / `+0.86%`
(7d `+1.22%`, 30d `+1.99%`, 90d `+1.60%`). PO `1.0444`, NEW `1.4435`,
spread `+0.3991`. Anchor `2026-04-07`, 442 days tracked, 23 brands in
today's window (43/58 baselined).

Scrape: 98 new messages across 14 channels. Export: 2,396 listings
(2,044 priced); dropped 18,601 → 18,340 expired, 261 sold, 0 dead links
**from a 300-of-2,396 sample** (per-run cap), so zero-dead is sample-scoped,
not exhaustive. Dedupe collapsed 951 reposts (26.4%). Sold tracer median
3d to sell (n=261). 207 price outliers kept in index.

Anomalies (2 lines):
- 4 published listing(s) have no resolved brand. Trilobe Nuit Fantastique
  (`NF03HG`) again named as the example — count 3 → 4, so the parser gap
  is growing alongside the tagtimesg promo blobs.
- 4 reference card(s) with asking spread >60% of median, widest
  rolex-124300 at 86.6%.

Zero-new-message channels (8, up from 6): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`. All but Goldman/SG Watch Insider
refreshed existing messages only.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
460,405 bytes, md5 `c095b8a4…` identical to source.

Delivery: group send NOT attempted — `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)". Note
`hermes send --list` with no args also reports no platforms configured at
all, i.e. the channel directory is empty now, not just missing Telegram.
Report sent to the user's DM via `send_telegram_message`.

## Run log — 2026-11-02 18:00 SGT

Exit 0. 87 new messages across 14 channels. Composite `1.1123`
(1.0964 → 1.1123, `+0.0159` / `+1.45%` 1d; 7d `+1.91%`, 30d `+5.66%`).

Export: 2,354 listings out (2,036 priced), dropped 18,633 — 18,356 expired,
277 sold, 0 dead links. 919 reposts collapsed (25.9%). Sold tracer 277, all
via reply link, median 3d to sell. Signals: 3,537 confirmed sales (median 5d),
2,254 price cuts, inventory 208.5% deeper than it looks. References: 356
published (169 full confidence), 174 too thin.

Anomalies (2 lines):
- 4 published listing(s) have no resolved brand. Trilobe Nuit Fantastique
  (`NF03HG`) again the example — same parser gap as the 2026-10-31 run.
- 5 reference card(s) with asking spread >60% of median (was 4), widest
  rolex-124300 at 86.6%. Same reference, one more card added.

Zero-new-message channels (6): `pngwatchdealer`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `tagtimesingapore`.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
462,413 bytes, live `meta.updated` 2026-11-02T18:17:33+08:00, current 1.1123.

Delivery: group send NOT attempted — `hermes send --list telegram` → "no
targets found for platform 'telegram'. Configured: (none)". Report sent to
the user's DM via `send_telegram_message`.

## Run log — 2026-11-03 12:00 SGT

Exit 0. 140 new messages across 14 channels. Composite `1.1214`
(1.1077 → 1.1214, `+0.0137` / `+1.24%` 1d). Pre-owned `1.0335`, NEW `1.4389`,
NEW-PO spread `+0.4054`. Led by Jaeger-LeCoultre, TAG Heuer, Cartier; Panerai,
Tudor, Rolex pulling the other way.

Export: 2,322 listings out (2,011 priced), dropped 18,639 — 18,379 expired,
260 sold, 0 dead links. 849 reposts collapsed (24.7%). Sold tracer 260, all
via reply link, median 3d to sell. Signals: 3,553 confirmed sales (median 5d),
2,253 price cuts (median -2.19%), inventory 209.3% deeper than it looks.
References: 355 published (169 full confidence), 174 too thin.

Anomalies (2 lines):
- 5 published listing(s) have no resolved brand — example is a tagtimesingapore
  11.11 promo blob, not a watch. Same class of parser gap as prior runs.
- 5 reference card(s) with asking spread >60% of median, widest rolex-124300 at
  86.6%. Unchanged.

Zero-new-message channels (8): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
463,338 bytes, md5 `f67cca78…` identical to source, live `meta.updated`
2026-11-03T12:15:12+08:00, current 1.1214.

Delivery: group send NOT attempted — `hermes send --list telegram` → "no
targets found for platform 'telegram'. Configured: (none)". Report sent to
the user's DM via `send_telegram_message`.

## Run log — 2026-11-04 18:00 SGT

Exit 0. 204 new messages across 14 channels. Composite `1.1306`
(1.1173 → 1.1306, `+0.0133` / `+1.19%` 1d; 7d `+4.33%`, 30d `+5.85%`,
90d `+2.51%`). Pre-owned `1.0459`, NEW `1.3933`, NEW-PO spread `+0.3474`.
Led by Breitling, Cartier, IWC; Jaeger-LeCoultre, Tudor, Zenith pulling the
other way.

Export: 2,383 listings out (2,034 priced), dropped 18,563 — 18,294 expired,
269 sold, 0 dead links. 943 reposts collapsed (26.2%). Sold tracer 269, all
via reply link, median 3d to sell. Signals: 3,618 confirmed sales (median 5d),
2,292 price cuts (median -2.19%), inventory 210.7% deeper than it looks.
References: 358 published (168 full confidence), 174 too thin, 27 brands.

Anomalies (2 lines, verbatim):
- 5 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint]
  Trilobe Nuit Fantastique Leather (Brown) NF03HG Grained Havana Dial | Mar'
  Same Trilobe NF03HG parser gap as the 2026-10-31 and 2026-11-02 runs.
- 5 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6%. Unchanged.

Zero-new-message channels (6): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
464,318 bytes, md5 `cf84c79f…` identical to source, live `meta.updated`
2026-11-04T18:16:17+08:00, current 1.1306.

Delivery: group send NOT attempted — `hermes send --list telegram` →
"no targets found for platform 'telegram'. Configured: (none)". Report sent
to the user's DM via `send_telegram_message`.

## Run log — 2026-11-06 18:00 SGT

Exit 0. 152 new messages across 14 channels. Composite `1.0953`
(1.1120 → 1.0953, `-0.0167` / `-1.50%` 1d; 7d `-0.88%`, 30d `+3.35%`,
90d `-2.91%`). Pre-owned `1.0496`, NEW `1.3953`, NEW-PO spread `+0.3457`.
Led down by TAG Heuer, Bvlgari, Breitling; Audemars Piguet,
Jaeger-LeCoultre, Cartier pulling the other way. 24 brands in today's
window, 43/58 baselined, `days_since_fresh=0`.

Export: 2,369 listings out (2,024 priced), dropped 18,614 — 18,302 expired,
312 sold, 0 dead links. 19,814 reposts collapsed (68.2%), 9,258 unique
watches. Link-check sampled 300/2,369. Sold tracer 312, all via reply link,
median 3d to sell. Signals: 3,719 confirmed sales (median 5d), 2,343 price
cuts (median -2.17%), inventory 212.4% deeper than it looks. References: 356
published (168 full confidence), 178 too thin, 25 brands. 217 price outliers
flagged, kept in index.

Anomalies (2 lines, verbatim):
- 5 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint]
  Trilobe Nuit Fantastique Leather (Brown) NF03HG Grained Havana Dial | Mar'
  Same Trilobe NF03HG parser gap as 2026-10-31, 2026-11-02 and 2026-11-04.
- 4 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches. (Was 5 cards / same rolex-124300 86.6%.)

Zero-new-message channels (7): `goldmanluxurysg` (no new and no update),
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.

Restatement: 2026-11-04 series point now `1.1358`, was logged as `1.1306`
on that run — the -1.50% 1d includes a +0.0052 restatement of the base, so
fresh movement is closer to -2.0%.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
465,364 bytes, md5 `8a4a309f…` identical to source, live `meta.updated`
2026-11-06T18:15:10+08:00, current 1.0953.

Delivery: group send NOT attempted — `hermes send --list telegram` → "no
targets found for platform 'telegram'. Configured: (none)". Report sent to
the user's DM via `send_telegram_message`.

## Run log — 2026-11-10 12:00 SGT

Exit 0. Only 2 new messages across 14 channels (thinnest run on record;
`thefinesttime`, `watchexchangesg`, `pngwatchdealer`, `watchdistrictsg` had
edits/views but no new posts). Composite `1.1077` (1.0939 → 1.1077, `+0.0138`
/ `+1.26%` 1d; 7d `+2.24%`, 30d `+2.85%`, 90d `+3.32%`). Pre-owned `1.0347`,
NEW `1.4234`, NEW-PO spread `+0.3887`. Led up by Rolex, Omega, TAG Heuer;
Hublot, Tudor, Patek Philippe pulling the other way. 43/58 brands baselined,
`days_since_fresh=0`.

Export: 2,313 listings out (2,023 priced), dropped 18,730 — 18,431 expired,
299 sold, 0 dead links. 20,546 reposts collapsed (68.6%), 9,393 unique
watches. Link-check sampled 300/2,313. Sold tracer 299, all via reply link,
median 3d to sell. Signals: 3,847 confirmed sales (median 5d), 2,452 price
cuts (median -2.15%), inventory 217.0% deeper than it looks. References: 363
published (168 full confidence), 179 too thin, 25 brands. 217 price outliers
flagged, kept in index.

Anomalies (2 lines, verbatim):
- 6 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[New Old
  Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006 Blac'
  (Unbranded count 5 → 6. The Trilobe NF03HG gap is gone — that listing has
  aged out of the window — and a Singer Reimagined NOS listing now fails
  brand resolution instead. Different listing, same class of parser gap.)
- 6 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches. (Was 4 cards; rolex-124300 unchanged at 86.6%.)

Zero-new-message channels (12): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts` (all no new and no update); plus
`watchdistrictsg`, `watchexchangesg`, `pngwatchdealer`, `thefinesttime`
(updates/views only, no new posts).

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
467,299 bytes, md5 `a35acea3…` identical to source, live `meta.updated`
2026-11-10T12:17:37+08:00, current 1.1077.

Delivery: group send NOT attempted — `hermes send --list telegram` → "no
targets found for platform 'telegram'. Configured: (none)". Report sent to
the user's DM via `send_telegram_message`.

Note: no 2026-11-09 log entry exists in this file even though the 18:00 run
on that date produced data (series point `1.0939`, scraper_log.json written
2026-11-09 18:15 SGT). That run never wrote its log — worth checking whether
the 18:00 automations are completing their reporting step.

## Run log — 2026-11-11 12:00 SGT

Exit 0. 125 new messages across 14 channels. Composite `1.1083`
(1.1104 → 1.1083, `-0.0021` / `-0.19%` 1d; 7d `+0.35%`, 30d `+3.74%`,
90d `+3.10%`). Pre-owned `1.0410`, NEW `1.4271`, NEW-PO spread `+0.3861`.
Led down by Tudor, Parmigiani Fleurier, Hublot; Omega, Panerai, Cartier
pulling the other way. 24 brands in today's window, 43/58 baselined,
`days_since_fresh=0`.

Export: 2,305 listings out (2,019 priced), dropped 18,713 — 18,447 expired,
266 sold, 0 dead links. 20,670 reposts collapsed (68.7%), 9,425 unique
watches. Link-check sampled 300/2,305. Sold tracer 266, all via reply link,
median 3d to sell. Signals: 3,873 confirmed sales (median 5d), 2,463 price
cuts (median -2.15%), inventory 217.6% deeper than it looks. References: 361
published (166 full confidence), 181 too thin, 25 brands. 217 price outliers
flagged, kept in index.

Anomalies (2 lines, verbatim):
- 5 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[New Old
  Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006 Blac'
  (Same Singer Reimagined NOS listing as 2026-11-10; Trilobe NF03HG still gone.)
- 5 reference card(s) have an asking spread over 60% of median, widest
  rolex-124300 at 86.6% — that usually means one reference number covers
  several distinct watches. (Was 6 cards; rolex-124300 unchanged at 86.6%.)

Zero-new-message channels (6): `watchcapital`, `goldmanluxurysg`,
`sgwatchinsider`, `HengWatch`, `kbluxury`, `watchhunts` (all no new and no
update). `watchplayboypteltd` had 2 new this run, so it is off the zero list.

Restatement: the 2026-11-10 series point now reads `1.1104`, was logged as
`1.1077` on that run.

Route drift: deployed `/api/watch-listings` matches repo. Page contract:
`www.0xsteamboat.me/watches` has every field it needs. Both clean.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
468,182 bytes, md5 `9414ec23…` identical to source, live `meta.updated`
2026-11-11T12:15:29+08:00, current 1.1083.

Delivery: group send NOT attempted — `hermes send --list telegram` → "no
targets found for platform 'telegram'. Configured: (none)". Report sent to
the user's DM via `send_telegram_message`.

Update 2026-11-11 (18:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 170 new messages across 14
channels, composite `1.1033` (+0.0030, +0.27% 1d; 7d +0.37%, 30d +3.80%, 90d
+2.52%), 2 anomaly flags, route drift and page contract both clean.
Exported 2,373 listings (2,044 priced); dropped 18,724 (18,439 expired, 285
sold, 0 dead links).
Zero-new-message channels this run (7): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`.

Restatement: the 2026-11-10 series point now reads `1.1003`, was logged as
`1.1104` on the 12:00 run. The 12:00 run's own current value `1.1083` is
likewise gone — today's series point is `1.1033`. Three consecutive runs have
each revised the previous day's point, so the 1d change is being measured
against a moving base; worth a look if day-over-day is read as signal.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
468,298 bytes, source md5 `acd35f78…`, live `meta.updated`
2026-11-11T18:15:59+08:00, current 1.1033.

Update 2026-11-12 (18:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 267 new messages across 14
channels, composite `1.1072` (−0.0335, −2.94% 1d; 7d +1.64%, 30d +7.23%, 90d
+8.49%), 2 anomaly flags, route drift and page contract both clean.
Exported 2,417 listings (2,063 priced); dropped 18,585 (18,302 expired, 283
sold, 0 dead links).
Zero-new-message channels this run (4): `goldmanluxurysg`, `sgwatchinsider`,
`HengWatch`, `tagtimesingapore`.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
469,265 bytes, live `meta.updated` 2026-11-12T18:15:13+08:00, current 1.1072.

Update 2026-11-13 (12:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 163 new messages across 14
channels, composite `1.1147` (−0.0002, −0.02% 1d; 7d +1.92%, 30d +8.79%, 90d
+7.25%), 2 anomaly flags, route drift and page contract both clean.
Exported 2,392 listings (2,043 priced); dropped 18,688 (18,422 expired, 266
sold, 0 dead links). Dedupe collapsed 21,057 reposts → 9,543 unique watches.
Zero-new-message channels this run (8): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
470,270 bytes, source md5 `8bf4b32e…`, live `meta.updated`
2026-11-13T12:16:45+08:00, current 1.1147.

Update 2026-11-14 (12:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 192 new messages across 14
channels, composite `1.1285` (+0.0050, +0.45% 1d; 7d +4.12%, 30d +10.26%, 90d
+9.94%), 2 anomaly flags, route drift and page contract both clean.
Exported 2,422 listings (2,030 priced); dropped 18,691 (18,444 expired, 247
sold, 0 dead links). Dedupe collapsed 21,328 reposts → 9,579 unique watches.
Zero-new-message channels this run (8): `watchcapital`, `goldmanluxurysg`,
`watchplayboypteltd`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.

Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
471,221 bytes, source md5 `6ae5cec4…` identical to live, live `meta.updated`
2026-11-14T12:16:32+08:00, current 1.1285.

Runner note: pipeline stdout is block-buffered when redirected (no TTY), so
`/tmp/sg-lwix-run.log` stays at 0 bytes until the process exits. Launching via
`nohup ... &` and polling the log worked; the run took ~6 min.

Update 2026-11-15 (12:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 163 new messages across 14
channels, composite `1.1265` (−0.0079, −0.70% 1d; 7d +4.25%, 30d +7.06%),
2 anomaly flags, route drift and page contract both clean.
Exported 2,429 listings (2,021 priced); dropped 18,700 (18,431 expired, 269
sold, 0 dead links). 269 sold by reply link (0 by edit), median 3d to sell.
Zero-new-message channels this run (8): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.
Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
472,268 bytes, live `meta.updated` 2026-11-15T12:16:09+08:00, current 1.1265.

Update 2026-11-15 (18:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 172 new messages across 14
channels, composite `1.1306` (+0.0033, +0.29% 1d; 7d +5.80%, 30d +7.45%, 90d
+8.66%), 2 anomaly flags, route drift and page contract both clean.
Exported 2,451 listings (2,025 priced); dropped 18,714 (18,424 expired, 290
sold, 0 dead links). 290 sold by reply link (0 by edit), median 3d to sell.
Dedupe collapsed 21,582 reposts → 9,647 unique watches.
Zero-new-message channels this run (9): `ChuanwatchSG`, `pngwatchdealer`,
`watchcapital`, `goldmanluxurysg`, `sgwatchinsider`, `HengWatch`, `kbluxury`,
`tagtimesingapore`, `watchhunts`.
Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
472,257 bytes, source md5 `3d131038…` identical to live, live `meta.updated`
2026-11-15T18:16:27+08:00, current 1.1306.

Update 2026-11-17 (12:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 192 new messages across 14
channels, composite `1.1352` (+0.0120, +1.07% 1d; 7d +2.17%, 30d +6.20%, 90d
+9.15%), 2 anomaly flags, route drift and page contract both clean. Pre-owned
`1.0353`, NEW `1.4722`, NEW-PO spread `+0.4369`.
Exported 2,451 listings (2,024 priced); dropped 18,628 (18,343 expired, 285
sold, 0 dead links). 285 sold by reply link (0 by edit), median 3d to sell.
Dedupe collapsed 21,808 reposts → 9,711 unique watches. 227 price outliers
flagged, kept in index. References: 356 published (169 full confidence), 194
too thin, 25 brands.
Anomalies (2 lines, verbatim):
- 4 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint]
  Trilobe Nuit Fantastique Leather (Brown) NF03HG Grained Havana Dial | Mar'
  (Trilobe NF03HG gap back; count 4, was 5 on 2026-11-11 and 6 on 2026-11-10.)
- 7 reference card(s) have an asking spread over 60% of median, widest
  patek-philippe-5712 at 118.4% — that usually means one reference number
  covers several distinct watches. (Card count up from 5; the widest card has
  moved off rolex-124300 86.6% to patek-philippe-5712 118.4%, a new record.)
Zero-new-message channels this run (8): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`, `watchhunts`.
Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
474,227 bytes, source md5 `812664ad…` identical to live, live `meta.updated`
2026-11-17T12:15:52+08:00, current 1.1352.

Restatement: the 2026-11-15 series point now reads `1.1173`, was logged as
`1.1306` on that run (−0.0133). Also note no cron.md entry exists for
2026-11-16 despite a series point (`1.1232`) and a full run's worth of data
being present — same gap as 2026-11-09: the run does the work but skips the
log write. Two known instances now, worth checking whether the 18:00
automations are completing their reporting step.

Update 2026-11-17 (18:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 215 new messages across 14
channels, composite `1.1261` (−0.0020, −0.18% 1d; 7d +1.43%, 30d +5.31%, 90d
+8.33%), 2 anomaly flags, route drift and page contract both clean. Pre-owned
`1.0319`, NEW `1.4753`, NEW-PO spread `+0.4434`.
Exported 2,519 listings (2,061 priced); dropped 18,633 (18,334 expired, 299
sold, 0 dead links). 299 sold by reply link (0 by edit), median 3d to sell.
Dedupe collapsed 21,919 reposts → 9,756 unique watches. 227 price outliers
flagged, kept in index. References: 358 published (170 full confidence), 195
too thin, 26 brands.
Anomalies (2 lines, verbatim):
- 4 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[Mint]
  Trilobe Nuit Fantastique Leather (Brown) NF03HG Grained Havana Dial | Mar'
- 7 reference card(s) have an asking spread over 60% of median, widest
  patek-philippe-5712 at 118.4% — that usually means one reference number
  covers several distinct watches.
Zero-new-message channels this run (6): `ChuanwatchSG`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`.
Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
474,185 bytes, source md5 `ab7da13a…` identical to live, live `meta.updated`
2026-11-17T18:16:19+08:00, current 1.1261.

Restatement: the 2026-11-17 point restated from `1.1352` (logged by the 12:00
run) to `1.1261` at 18:00 (−0.0091) as the evening round added 2,679 listings
to the day's pool. 2026-11-16 now reads `1.1281`.

Update 2026-11-18 (18:00 SGT run): unchanged on delivery. `hermes send --list
telegram` → "no targets found for platform 'telegram'. Configured: (none)", so
the group was skipped per instruction; report sent to the user's DM via
`send_telegram_message`. Pipeline healthy: exit 0, 223 new messages across 14
channels, composite `1.1238` (−0.0202, −1.77% 1d; 7d −0.46%, 30d +4.61%, 90d
+9.84%), 2 anomaly flags, route drift and page contract both clean. Pre-owned
`1.0391`, NEW `1.4487`, NEW-PO spread `+0.4096`.
Exported 2,625 listings (2,107 priced); dropped 18,432 (18,147 expired, 285
sold, 0 dead links). 285 sold by reply link (0 by edit), median 3d to sell.
Dedupe collapsed 22,416 reposts → 9,817 unique watches. 229 price outliers
flagged, kept in index. References: 367 published (172 full confidence), 196
too thin, 26 brands.
Anomalies (2 lines, verbatim):
- 3 published listing(s) have no resolved brand (a classified watch should
  always resolve one — check parser/brands.py coverage). Example: '[New Old
  Stock] Oct 2024 Singer Reimagined Track 1 Bold Edition Strap SR006 Blac'
- 7 reference card(s) have an asking spread over 60% of median, widest
  patek-philippe-5712 at 120.3% — that usually means one reference number
  covers several distinct watches.
Zero-new-message channels this run (7): `watchdistrictsg`, `watchcapital`,
`goldmanluxurysg`, `watchplayboypteltd`, `sgwatchinsider`, `HengWatch`,
`kbluxury`.
Space asset `/data/watch-index.json` re-uploaded and verified: HTTP 200,
475,232 bytes, live md5 `08a66f1e…` identical to source, live
`meta.updated` 2026-11-18T18:15:37+08:00, current 1.1238.
