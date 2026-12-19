---
marp: true
title: NEUstudy — Cleanup Pass Review
paginate: true
size: 16:9
style: |
  section { font-family: "DM Sans", "Segoe UI", sans-serif; color: #17312b; background: #f7f8f4; }
  h1, h2 { color: #17312b; font-family: "Manrope", "Segoe UI", sans-serif; }
  .muted { color: #5f706a; font-size: 0.8em; }
  .assert { font-size: 1.1em; font-weight: 700; color: #1f5f4f; }
  code { background: #e8eeea; }
  table { font-size: 0.62em; }
  pre { font-size: 0.62em; background: #eef3ef; border: 1px solid #d8e3dc; }
---

# NEUstudy cleanup pass made the prototype safer to read and demo
**NEU Academic Integrity & True Competency Analytics** — branch `cleanup-pass`

- Scope: pipeline/API/dashboard cleanup + verification evidence (no academic screening labels changed).
- Evidence base: repo code, `git log --stat`, Phase 2 commit `c96dfc1`, Phase 3 verification outputs.
- Boundary: decision-support screening only; not a cheating verdict.

<div class="muted">Source: README.md, DECK_FROM_DIFF_SCAFFOLD.md, git log</div>

---

## The repo already had the right analysis shape, but the delivery path was fragile
**Core idea:** the value was present; the cleanup targeted data handling, API behavior, and dashboard wiring.

| Area | Grounded fact |
|---|---|
| Pipeline | `process_lop_analysis.py` cleans data, builds class/student features, writes processed CSV outputs. |
| API | `platform_api.py` serves summary/classes/students/timetable/analyze over processed CSVs. |
| Dashboard | `static/index.html` shows KPIs, charts, class table, student table, upload. |
| Phase 2 change size | `c96dfc1`: 4 files changed, 689 insertions(+), 105 deletions(-). |

<div class="muted">Source: process_lop_analysis.py, platform_api.py, static/index.html, git show --stat c96dfc1</div>

---

## One flow connects raw CSV to reviewable outputs
**Core idea:** every change stayed inside this existing flow.

```text
Raw CSV / upload.csv
        |
        v
process_lop_analysis.py
  clean_data (single parse) -> course features -> anomaly score/labels
        |                          -> adjusted scores / TCI
        v
data/processed/*.csv  (class/student/adjusted/quality)
        |
        v
platform_api.py  (/api/summary, /api/classes, /api/students, /api/analyze)
        |
        v
static/index.html dashboard (filters, pagination, charts, upload)
```

<div class="muted">Source: process_lop_analysis.py, advanced_analysis.py, platform_api.py, static/index.html</div>

---

## Phase 2 removed avoidable work and dead wiring
**Core idea:** same outputs/contracts, less accidental complexity.

- `clean_data` refactor: source CSV parsed once; missing-value stats computed from loaded frame (`original_missing`), no per-column `pd.read_csv(path, usecols=[col])` reread loop.
- Course/quality merge simplified: `class_quality` merged directly with course aggregates; conflicting aggregate columns dropped before merge; expected output columns preserved.
- `make_adjusted_scores` contract clarified: unused `clean` parameter removed; caller now `make_adjusted_scores(prediction_dataset, class_anomalies)`.
- Dashboard wiring fixed: `#class-search`, `#class-filter`, `#student-search`, `#student-filter`, `#classes-more`, `#students-more` now drive reload/append behavior.

<div class="muted">Source: process_lop_analysis.py, advanced_analysis.py, static/index.html, c96dfc1 diff</div>

---

## Phase 3 made reads safer and summary responses bounded
**Core idea:** protect active result files and cap payload growth.

- Reader-snapshot locking: `_snapshot_active_dir()` increments `_active_readers`; `_read_csv()` reads under `try/finally` and `_release_active_dir()` decrements with `max(0, _active_readers - 1)`.
- `/api/analyze` waits for active readers before swapping `_active_dir/_active_upload_dir`, clears CSV cache, then removes old upload dir.
- Repeated CSV reads use mtime/path-keyed cache (`_csv_cache`, key = path + mtime_ns + size); cache cleared on analyze swap.
- `/api/summary` distribution payload reduced from full per-student arrays to 8-bin histograms (`gpa_bins`, `normalized_gpa_bins`, `tci_bins`).

| Metric | Baseline | After | Evidence |
|---|---:|---:|---|
| Summary distribution payload (5,067 students) | 70,295 B | 184 B | Phase 3 measurement: 382.0x reduction |

<div class="muted">Source: platform_api.py, static/index.html, Phase 3 verification output</div>

---

## Verification passed where runnable; full analytics tests are environment-blocked
**Core idea:** contracts were checked, but the data stack is missing here.

- `python3 -m py_compile process_lop_analysis.py advanced_analysis.py platform_api.py tests/test_analytics.py tests/test_smoke_contract.py` → `PY_COMPILE_OK`.
- `python3 -m unittest discover -s tests -v` → `Ran 4 tests ... FAILED (errors=1)`.
- Passed: `tests/test_smoke_contract.py` (3 tests OK: AST parse, Phase 3 contract strings, dashboard wiring/empty/end-state tokens).
- Blocked: `test_analytics` import error `ModuleNotFoundError: No module named 'numpy'` (`tests/test_analytics.py:7`); FastAPI/pandas/sklearn stack also not installed in this environment.

<div class="muted">Source: Phase 3 verification output, tests/test_smoke_contract.py, tests/test_analytics.py</div>

---

## The caveats stay visible in the product and in this review
**Core idea:** screening signals need limits stated next to them.

- Screening labels are review signals (`HIGH_INFLATION`, `UNUSUALLY_STEEP`, `SUSPICIOUS_DISTRIBUTION`, `NOT_FLAGGED`), not cheating verdicts.
- Timetable is shown as independent stats: "Bản ghi TKB được hiển thị độc lập; không ghép giả với các lớp điểm."
- `/api/analyze` is synchronous for this local prototype (15-minute timeout); no background queue.
- Dashboard behavior verified by code/contract in this environment; browser runtime not executed here (agent-browser skill installed, FastAPI/uvicorn deps missing).

<div class="muted">Source: README.md, platform_api.py, static/index.html, Phase 3 verification note</div>

---

## Live demo script (concise)
**Core idea:** show the cleaned flow, then the guardrails.

1. Start API: `uvicorn platform_api:app --host 127.0.0.1 --port 8000`; open `/`.
2. Initial render: confirm KPIs/charts load and class table defaults to flagged-only view.
3. Filter/search: type in class search, toggle class filter, type student search, change student level; confirm table reloads from page 1.
4. Pagination/empty state: click “Tải thêm” until button becomes “Đã hết dữ liệu”; enter a non-matching query to show empty-state row.
5. Upload: POST a valid CSV through UI; confirm refreshed dashboard and sanitized error on invalid CSV (no traceback/path).

<div class="muted">Manual browser checks listed because local FastAPI/uvicorn runtime was not available in this environment.</div>

---

## Source map
**Core idea:** every claim traces to a file or verification output.

| Slide | Claim | Source |
|---|---|---|
| 1 | Branch/scope; decision-support only | `README.md`; `DECK_FROM_DIFF_SCAFFOLD.md`; git branch/log |
| 2 | Pipeline/API/dashboard roles; Phase 2 size | `process_lop_analysis.py`; `platform_api.py`; `static/index.html`; `git show --stat c96dfc1` |
| 3 | End-to-end flow | `process_lop_analysis.py`; `advanced_analysis.py`; `platform_api.py`; `static/index.html` |
| 4 | Single-pass `clean_data`; no per-column reread; merge simplification; `make_adjusted_scores` signature/caller; dashboard controls wired | `process_lop_analysis.py`; `advanced_analysis.py`; `static/index.html`; `c96dfc1` |
| 5 | Reader-snapshot lock/leak guard; analyze swap/wait/cache clear; mtime/path-keyed CSV cache; 70,295 B → 184 B (382.0x, 5,067 students) | `platform_api.py`; `static/index.html`; Phase 3 verification output |
| 6 | py_compile OK; unittest 4 ran/1 import error; smoke 3 OK; numpy blocker (`tests/test_analytics.py:7`) | Phase 3 verification output; `tests/test_smoke_contract.py`; `tests/test_analytics.py` |
| 7 | Screening labels are signals; timetable independent; sync analyze; browser runtime not executed | `README.md`; `platform_api.py`; `static/index.html`; Phase 3 verification note |
| 8 | Live demo steps | `platform_api.py`; `static/index.html`; Phase 3 manual-check list |
