# COMEXT monthly update redesign (2026-12-19)

Problem: bot commit a6c51b5 committed partial 2026-10 (non-EU/Extrastat
only, all 26 EU partners missing) because the old script fetched whatever
COMEXT returned for the "latest month" (which itself returned a future
month with zero values) with no completeness check.

## Design
Mirrors hungary_foreign_trade_dashboard `data-update.yml`:
- **Gate** (daily 07:15 Europe/Budapest, stdlib-only): reads
  `data/vintage/comext_monthly.json`; publishing window = period end
  +35..+55 days. Outside window and no missed state: no network.
- **Probe** (stdlib, 2 COMEXT requests): month is complete iff WORLD
  TOTAL (both flows), all EU-26 partner TOTALs, and non-EU sentinels
  (US/CN/GB/CH/UA/XS/TR/KR) are present. Non-EU-only = incomplete.
- **Update** (only if probe complete): fetch trailing 4 months, validate
  every month (EU partners, exact KSH chapter set 01–97/99 + TOTAL
  — COMEXT product `00` rejected — both flows, no dup keys, no
  null TOTAL, rows/partners ≥85% of previous month, flow totals within
  [0.5,1.8]× previous, partner sum within 2% of WORLD for new month).
  Any failure: nothing written. Atomic parquet replace; vintage updated.
  Existing incomplete months in the replace window are dropped (repair).
- **Probe failure** (e.g. COMEXT HTTP 500 on 2026-12-19): queries retry
  429/5xx/timeouts/network errors 4 attempts with backoff (Retry-After
  honoured, capped 30s; else 2/5/10s), other HTTP errors fail fast.
  Exhausted retries return JSON `status="error"` (completeness unknown,
  distinct from `incomplete`), exit 0, nothing fetched. Scheduled
  transient errors inside the window warn and retry next day; manual,
  non-transient, missed-month, or gate-crash failures open a deduped
  `update-failure` issue and fail the run. Explicit `--update` after a
  complete gate exits 2 on probe error/incomplete, so issues are never
  auto-closed without a commit.
- **Missed release**: past window+3 days grace and still incomplete →
  deduped `missed-release` issue + persisted `missed_release` state
  (gate then retries daily regardless of window). Auto-closed on the
  successful complete-month commit. Update-leg failures get a deduped
  `update-failure` issue, likewise auto-closed on success.

## Files (paths mirror repo)
- `scripts/update_monthly.py` — replaces old script (gate/probe/update)
- `.github/workflows/monthly-update.yml` — replaces monthly cron workflow
- `data/vintage/comext_monthly.json` — new state record (bootstrap:
  latest complete 2026-09, expected 2026-10)
- `tests/test_update_monthly.py` — synthetic gate/probe/validation/retry tests

## State / not done
- Implemented + unit-tested locally; live probe verified 2026-12-19:
  2026-10 incomplete (all EU missing, WORLD absent), 2026-09 complete.
- NOT pushed; NOT run end-to-end in GitHub Actions; full fetch path
  reuses existing `src.reference`/`scripts.fetch_full.fetch_one`
  interfaces (read, not executed, in this environment).
- Partial October remains in the committed parquet until either the
  complete month lands (first update replaces it) or a6c51b5 data is
  reverted manually — decision for Márton.
- Window lags (35/55/58) are calibrated to this episode (Oct incomplete
  on Dec 19 = t+49); adjust if Eurostat timing differs systematically.

## Dashboard universe (KSH-comparable)
Special partner codes (QP–QZ) are excluded from every dashboard
total/aggregate/ranking at load (`apply_dashboard_universe`);
they stay in the raw fetch/parquet only for WORLD completeness
validation. Chapters are exactly the KSH set (01–97, 99); COMEXT
`00` is neither fetched nor served. 2026 Q3 after exclusion:
imports €41.08bn vs KSH €41.34bn (−0.6%), exports €42.74bn vs
€42.67bn (+0.2%).
