 # CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

Kindergarten management information system (HTTTQL course project, 2-person team). The survey (khảo sát) phase is done and the repository is now in the **analysis (phân tích) phase**: it contains only Vietnamese Markdown documents (`docs/survey/`, `docs/analysis/`), the lecturer's guide PDF and the grading checklist. There is no source code, build, lint or test command yet. Install, database, seed data and demo accounts are planned for the programming phase (see `README.md`).

All documents are written in Vietnamese. Write new content in Vietnamese with the same style: short declarative sentences, tables for structured content.

## Exam review site (`on-tap/`)

A separate local study site for the user's OOP final exam (multiple choice plus a short written explanation), not part of the graded product; it must not change `src/`, `prototype/` or `database/`. The user requires three steps, each approved by them before the next starts: survey (`on-tap/docs/01-khao-sat.md`, approved), analysis and design (`02-phan-tich.md`, `03-thiet-ke.md`), then code as 3a backend plus all content and 3b UI, with 3b started only after 3a is approved. The design docs are the source for rules (QT-OT-*), schema and API. Content tree for both theory and exercises: general OOP, group project source code, group project analysis and design; exercises have several difficulty levels and past right/wrong answers are stored. Check every question about the project against the code itself, because `README.md` counts can be stale. General OOP theory (branch C) follows the lecturer's slides in `C:\Users\Admin\Downloads\OOP_Bai08(vi)` (listed as BG01–BG16 in `02-phan-tich.md`), with C# examples that are compiled to verify answers; the project branches use Python. Where a slide differs from real C#, the lesson states both. All steps, including 3a and 3b, are built and approved. There are 37 topics and 296 questions in `on-tap/content/` (first option is always the right one, 2 questions per level per topic), the API is in `on-tap/ontap/` and the UI in `on-tap/web/` (plain ES modules, hash routes, no build; colours only through the CSS tokens). Run it with `python on-tap/server.py` (port 8100, progress in the git-ignored `on-tap/data/on-tap.db`, which holds the user's real study history: test with `--db` on a temporary file), all tests with `python -X utf8 -B -m pytest on-tap/tests -q -p no:cacheprovider -n 6` (about 25 s, `test_ui.py` drives real Chrome), and `python -X utf8 -B on-tap/tools/check_content.py [topic codes]` after any content edit. Project questions quote one line of the repository in `contains`: when that line changes in `src/`, `docs/` or `database/`, `test_content.py` fails and the question must be reviewed. Unit testing is only touched on briefly and no question asks about the team's test code.

## Frontend (`prototype/`)

The repository now also holds a runnable system: `python prototype/server.py` serves the Python/SQLite API and the HTML/JS screens MH-01–MH-14. Over the server every screen is drawn by `prototype/shared/api-ui.js` from API data; `mh-NN/app.js` is the old static demo for `file://`. Design tokens are in `shared/base.css`, fonts are self-hosted in `shared/fonts/` (`shared/fonts.css`), and the design rationale is in `docs/design/design-system.md`. Keep UI wording plain Vietnamese with action-named buttons (no "SQLite", "demo", `#id` in user-facing text). Backend (`src/`) is not touched by UI work without asking. The day rail (MH-08/09/11) uses hard-coded `dayMilestones` in `api-ui.js` that must match the MH-03 config (teachers cannot read it). The demo DB is mutated by manual UI tests; rebuild with `python -I database/build_demo_db.py`. Sidebar, account card and business clock come from `shared/navigation.js` (`DemoNav`) and the shell in `api-ui.js`; after pulling schema changes restart the server (it upgrades the demo DB in place). After login every role lands on the hub **Việc hôm nay** (`entry.js` + `workday.js`): today's tasks, shortcuts, the approval queue for approvers, Ctrl+K search, recent items and reminders. A direct link still opens its screen; one outside the role stays on the hub with the reason. `workday.css` uses only `base.css` tokens. On MH-09 a teacher locks through `[data-lock-class]` and a confirm drawer that lists the children to check. Closing a drawer with unsaved input asks first. When testing, reload CSS/JS with `fetch(url, {cache: "reload"})` because the static server caches.

Backend testing: `tests_backend/` is the current suite (18,302 cases, about 160 s). Run `python -X utf8 tests_backend/run.py -n 11 [-v] [test_file.py] [-k expr]`. It is expected to be fully green: all 39 bugs in `docs/test-report-api.md` are fixed (extra regression cases in `test_32_fixes.py` to `test_42_report_notes.py`). Do not edit `src/` or `database/` while it runs, or the run is voided. One person has one account: `TAI_KHOAN.vai_tro_co_ban` is the main subsystem, extra ones are rows in `CAP_HE_THONG_CON` (`01/subsystem_grant`, `01/subsystem_revoke`), and every request still acts in exactly one role, so never merge functions of two roles. Because one person can hold both the maker and the approver role, every approval must block the maker by account id with 403 (`creators()` in the approval flow, or `allowed(...)`), and a new record that needs approval must store `nguoi_lap` (and `nguoi_trinh` if someone else can submit); add the new decision to `DECISIONS` in `test_41_subsystems.py`. Compare names with `plain` from `src/shared/text.py`. A new child with the same name and birthdate as another is refused (field `khac_tre`) unless the ID numbers differ or the office gives a basis in `khac_tre`; the basis is always kept in `LICH_SU_HO_SO` (`doi_chieu_trung`), and bulk import always refuses. Store report scopes through `scope_code` in `src/shared/reporting.py`, which also owns the metric-to-department map (one department may own several metrics: Kế toán has `THU` and `CONGNO`). A `Loại báo cáo` catalog entry needs `chi_tieu`, `bo_phan`, `pham_vi`, `ky`, `han_gui` and a validity range that covers the first day of `ky`. `den_muon` starts exactly at `ban_giao`, not at `don_den`. An assignment line that clashes is refused on save; the only exception is a homeroom swap (UC-05), saved with a warning and blocked on submit until the other line exists. Report line notes and attachments live in `GHI_CHU_DONG_BAO_CAO` and `TEP_BAO_CAO`, one set per version, locked by triggers once the version leaves `Nháp`; a note must point to a line returned by the metric's `lines()`, so a new metric needs `line_unit` and `lines()`. A metric may also return `parts` (named component numbers, as `DebtMetric` does): each part is saved as an extra `ANH_CHUP` row of the version, compared by value only, and its evidence is the main row's `NGUON_ANH_CHUP`. A service that changes data a metric reads must publish `SourceDataChanged`, or an approved report never turns to `Cần cập nhật`. File input goes through `FileField` inside a `RowsField`, which also raises the body limit for that action only; allowed types and limits are in `Attachment` (`src/tv2/domain/reports.py`). The web server serves only the file types in `STATIC_TYPES` (`src/presentation/http_server.py`); add a new asset type (for example images) there and in `test_36_output.py`, or it returns 404. A new action needs a row in `tests_backend/contract.py`, a `@case` in `cases.py` and a row in Appendix A of `docs/design/ma-tran-chuc-nang.md`. Expected results come from the docs, never from `src/`; if code and docs differ, the docs win. Exception decided by the user: a teacher recording an arrival after the 09:00 lock changes attendance at once. Client-supplied `?date=`/`?time=` and the OTP in the response count as bugs; tests move the server clock with `api.at(day, hour)`. Never use `skip`, `xfail` or loose status asserts. Root cause and tested hypothesis per bug are in `docs/root-cause-api.md`. The business clock is server-side only: set it in the config or with `prototype/server.py --day YYYY-MM-DD --time HH:MM`; the server drops `?date=`/`?time=` and the UI clock is read-only. OTP codes appear only in the server log (`kms.auth`). Ask `StaffDirectory.work_status(staff, day)` for whether someone works on a day (login, sessions, accounts, assignments all use it); never read `BIEN_DONG_NHAN_SU` directly for that. Attendance result order is arrival > long leave > teacher conclusion (`09/absence_conclude`) > `Chờ xác minh`; an absence notice is only a basis, linked in `baoNghi` and shown as "Báo nghỉ" in the 08:30 handover, and never sets the result by itself. In tests call `api.app.capture_handover(day, "08:30")` before `lock` to get a normal day; `lock` alone builds the rows late and leaves `baoNghi` empty. `Nghỉ dài ngày` is an independent placement row that never closes the class placement. Returning a bill (`12/bill_decide`) needs `y_kien`, like the other returns. The office (`vp`) creates only class catalogs, not `02/catalog` (UC-02, decided by the user). `Chuyển lớp` needs an active source class different from the target, checked on submit and on approval. Short leaves that touch (only weekends or approved holidays between them) are summed against the 5-day limit. Publishing a bill (`12/bill_publish`) spends the child's credit on that bill automatically, oldest receipt first; to test the manual `13/credit`, create the debt after publishing. Money taken back from a credit-paid charge is a negative `BUT_TOAN_PHAN_BO` row and returns to the source receipt. When a view or trigger in `schema_sqlite.sql` changes, add it to `REFRESHED_VIEWS` or `REFRESHED_TRIGGERS` in `src/infrastructure/schema.py`, and a new column or object to `ADDED_COLUMNS` or `ADDED_OBJECTS`; `_sync_structure` then applies them to existing demo and live databases. The running schema is version 2 (`PRAGMA user_version=2`): `schema_sqlite.sql` builds 65 base tables, then `merged_schema.py` merges them into 60 tables plus 5 read-only views with the old names (`QUYEN`, `SO_DU_CO` and others). Insert through the merged columns (`CAP_QUYEN.ma_quyen`, not the generated `quyen`), and check in the service what an old table's primary key used to guarantee. `test_operations.py` covers the merge and upgrade. **Cross-subsystem reads:** SQL in `src/tv1` never names a TV2 table and the other way round. A business check calls a method of `src/shared/contracts.py` that the owner implements; a screen query reads a read-only `XEM_...` view that the owner publishes at the end of `schema_sqlite.sql` and lists in `PUBLISHED_VIEWS` (`schema.py`, which also upgrades old databases). A view shows only the columns the other side needs, never passwords or ID numbers. A new table must be added to `OWNED` in `tests/test_architecture.py`, or that test fails. A plan line in `PHAN_CONG` has no status of its own: read `coalesce(p.trang_thai, a.trang_thai)` with its `PHUONG_AN_PHAN_CONG`. **Statuses and domain classes:** never write a status as a literal in Python code; use the enum members in `src/shared/statuses.py`, or the enum of the owning domain module (`TripStatus`, `ReportStatus`, `DayStatus` and others). Short names such as `APPROVED` unpack an enum by order, and enum values must equal the column's `CHECK` list. A domain class that sets public attributes in `__init__` needs `@immutable` from `src/shared/immutable.py` (rows through `read_only`, lists as tuples); state that must change goes in a private field with a read-only property, as in `Account`. `tests/unit/test_domain_guards.py` checks all of this. **Screen queries** must not grow with the number of children (`tests/integration/test_query_count.py`); permission results are remembered only within one screen build, never across requests. **Sample data:** `seed_demo_rosters.sql` runs at every start and must be repeatable; `seed_demo_history.sql` (September 2026 of class C, three fee periods, five approved reports) runs once, when the database is created. Its figures are computed by hand in `docs/doi-chung-bao-cao.md` and checked by `tests_backend/test_45_sample_month.py`: change the hand table first. September 2026 is therefore occupied, and class C has a 200,000 credit. **Attendance period** locks by itself at the lock time of its last school day (`AttendancePeriod`); there is no lock command. **Debt reminders** (`13/debt_reminder`) go to `LICH_SU_NHAC_NO`, which is append-only; the overdue list covers all periods. `config/production.json` is the live mode: its own database created once by `database/init_live.py`, real clock, no seed, no demo logins, no role without a session; `check_live` refuses a demo file and the demo mode refuses a live file. `GET /api/metrics` returns request counters. Back up with `database/copy_verified.py`, never by overwriting.

Browser testing: `tests_e2e/` drives real Chrome with pytest-playwright and Page Objects (`tests_e2e/README.md`). Run `python -X utf8 -m pytest tests_e2e -c tests_e2e/pytest.ini -n 8 [-m p0] [-k expr]` (about 5 minutes). All 1,141 tests are expected to be green: bugs E01 to E16 in `docs/test-report-e2e.md` are fixed, so a red test is a regression. Run it alone, not next to `tests_backend/`: even at 8 workers each, the pages of the 13-page load test in `test_00_server.py` then need 8 to 16 s (about 2 s otherwise) and can pass its 10 s limit. That red is CPU contention; do not raise the limit. Each worker has its own server and temporary DB, and the run fails if `src/`, `prototype/`, `database/` or `config/` changes while it runs. Set up context with `tests_backend/cases.py`, do the step under test through a page object, and never use sleeps, `skip` or `xfail`. Login ends on the hub, so follow it with `EntryPage.enter(number, role)` (shortcut click) and use `expect_screen` only after a direct link. Locate controls by their `#api-*` id: until `api-ui.js` draws the screen, the static demo markup of `mh-NN/index.html` is visible and has buttons with the same names. A new action needs a route in `tests_e2e/pages/screens.py`, otherwise `test_01_actions.py` fails. A form opened from a detail drawer gets the whole old row as default values, so `ly_do` and `y_kien` are blanked there (`data-op` in `api-ui.js`); a new reason or opinion field with another name must be blanked too. UI rules set by these fixes: call the server only through `DemoNav.request`/`requestJSON` (Vietnamese network errors); after a save call `finish(text)`, never `load()` then `message()`; every column an API panel returns needs a label in `names` or `officeLabels`; class selects take `data.groups` through `classChoices` (state per day comes from `class_choices` in `src/tv1/data/catalog.py`); tab aliases in `defaults` must not shadow a real panel key of another screen; the arrival list opens filtered on `Chưa đón`, and group arrival and group departure always go through the confirm dialog (departure asks a recipient and a time per child). PDF output is a print page saved from the browser: build it with `printPage`, `printTable` and `printFacts` in `api-ui.js`, which escape all text; there is no PDF library.

Old API tests: the user distrusts `tests_api/`, so do not extend it. Of its 362 functions only the 146 in `tests_backend/old_kept.txt` were judged correct (reasons in `tests_backend/OLD_TESTS.md`; run `python -X utf8 -m pytest "@tests_backend/old_kept.txt" -p no:cacheprovider -q`). The full old suite (run `python -I -m pytest tests_api -p no:cacheprovider`, about 4.5 minutes; scope and gaps in `tests_api/COVERAGE.md`). It builds a private DB copy per test from `database/` seed files without `seed_demo_history.sql` (as `tests/support.py` does), so keep `seed_demo.sql` holding at least one staff member without an account (GV04, id 9). All 2,257 passed before the L01-L06 fixes; the full suite has not been rerun since, and the functions outside `old_kept.txt` that rely on `?date=`/`?time=` or the OTP in the response are expected to fail now. The 10 backend bugs they found are fixed (see `docs/AUDIT_LOG.md`). Do not loosen a failing test: decide whether the test or the backend is wrong. A teacher recording their own arrival after the 09:00 lock updates attendance directly by design (`sync_after_trip`), which the tests assert.

Test matrix: `docs/ma-tran-kiem-thu.md` maps case codes (`TC-<group>-<n>`) to an owner, use case, rule, technique and one test in `tests/`. `tests/test_test_matrix.py` fails when a listed test is renamed or a total is wrong, so change both together. The owner column is the subsystem, not the author of the code.

## Team and branches

- TV1 owns NV 01 (hồ sơ trẻ), 02 (xếp lớp), 03 (điểm danh), 07 (suất ăn) and writes the shared platform `F1.0` (UC-01–UC-03). Branches: `survey/member-1`, now `docs/analysis/member-1`.
- TV2 owns NV 04 (nhân sự), 05 (phân công), 06 (học phí), 08 (đón trả), 09 (báo cáo). Branches: `survey/member-2`, now `docs/analysis/member-2`.
- Work happens on a member branch and reaches `main` only through a pull request reviewed by the other member. When working on one member's branch, do not commit to or push `main` or the other member's branch; syncing the current branch by merging them in is fine.

## Document architecture (`docs/survey/`)

- `README.md` is the hub: problem statement, simulated scenario (§1), glossary (§3), subsystem principles (§4), the five subsystems with "Có / Không có" tables (§5), shared data and its single owner (§6), the business × subsystem T/D/X matrix (§7), draft BFD / use cases / cross-subsystem rules against the checklist (§8), scope (§9) and non-functional requirements (§10).
- `0N-*.md` are the 9 business processes (NV01–NV09). Each follows the same 9 sections: purpose, actors, current process (4W+1H table "Ai, ở đâu và khi nào"), inputs, outputs, forms, rules, limitations, requirements. Sections 1–8 describe the **current (simulated) practice**, except content labelled *(đề xuất)*; section 9 describes the new system. The section 7 rule table has a **Loại** column: `Hiện trạng`, `Hiện trạng có bổ sung` (current practice plus new-system checks or logging) or `Đề xuất` (new system only). Give every new rule a Loại and keep that split when editing.
- `forms/mau-0N-*.md` are simulated forms (Mẫu 01–08) with scenario data that is cross-checked between processes (same child codes, dates, amounts). If you change a number, rule or date in one form or process, recheck the forms that reuse it (e.g. Mẫu 02 ↔ 03 ↔ 04 ↔ 05, Mẫu 06 ↔ 07). Parts of Mẫu 02, 03, 05 that follow new-system flows are labelled as test data at the top of each form.

## Analysis architecture (`docs/analysis/`)

- `README.md` holds the split of work, status, the agreed cross-subsystem flows (§2) and the UC index (§5 TV1 and F1.0, §6 TV2).
- `use-cases/uc-NN-*.md` are 18 use cases: UC-01–03 for `F1.0`, UC-04–10 for TV2, UC-11–18 for TV1. Each starts with a header table (nhánh chức năng `F1.x.y`, tác nhân chính/phụ, điều kiện trước/sau), then main flow, sub-flows, alternatives, transaction data, scenario test cases ("Ca kiểm thử từ kịch bản") and traceability.
- `diagrams/bfd-toan-he-thong.md` is the full three-level BFD (7 branches, 14 leaves, one form per leaf) with the leaf → form → UC table, plus the 43 detailed survey functions. Branch codes there (`F1.1` = Quản trị hệ thống) are not the survey codes (`F1.1.y` = hồ sơ trẻ): say "mã khảo sát" when using the latter, and call those 43 "chức năng chi tiết", not leaves. `diagrams/bfd-tv2.md` details TV2's leaves. `diagrams/use-case-toan-he-thong.md` is the use case diagram.
- Design-level diagrams are in `docs/design/`: `uml-lop-he-thong.md` (one shared class diagram; its image is rendered from `uml-lop-he-thong.mmd` with the Mermaid ELK layout), `so-do-hanh-vi.md` (sequence and state) and `so-do-goi.md` (packages). They use real class and method names, so update them when the `src/` structure or the drawn call chains change. `diagrams/bieu-do-lop-he-thong.md` stays the analysis-level domain model (48 entities). In `diagrams/erd-he-thong.md` only the 48 entity rows may start with `| D<n> | TABLE_NAME |`, because `database/test_constraints.py` counts them; tables of implementation objects put the table name first.
- `traceability.md` maps NV, `F1.x.y`, `YC`, `QT` and `UC`: parts 1–3 by TV1, parts 4–6 by TV2, part 5 is the cross-subsystem flow table.
- Leaf function codes and names come from survey README §8.1 and must stay identical there. The same leaf, actor or flow appears in the UC header, both BFD files, `traceability.md` and `docs/analysis/README.md`; change them together.

## Conventions that span files

- Codes: rules `QT-<NV>-<n>` (prefixes HS, XL, DD, NS, PC, HP, SA, DT, BC), requirements `YC-<NV>-<n>`, form references `HS-01`, `DD-01`, …, BFD functions `F1.x.y` where `x` is the NV number, NFRs `NFR-<n>`. Rules reference each other by code across files, so grep for a code before renaming or renumbering it.
- Single data owner: each kind of data has exactly one subsystem that creates and edits it (README §4, §6). Other subsystems only read confirmed ("đã chốt") data. New content must not give edit rights to a second subsystem.
- Terminology (README §3): "đón" means only the morning drop-off (lượt đón, khung đón). The afternoon side uses "nhận trẻ", "người nhận trẻ", "nhận trẻ hộ", "nhận trẻ về sớm". "Báo nghỉ" is a child's absence notice (NV08). A teacher's short leave (≤5 working days, "nghỉ ngắn ngày") is a leave request in NV05 (QT-PC-06) and does not lock the account; longer leave ("tạm nghỉ") is a staff change in NV04 (QT-NS-03) and locks the account.
- Class sizes must stay within the per-age maximum of Điều 15 Điều lệ Trường mầm non (NV02 §3). Scenario: Nhà trẻ 1 = 20, Mầm 1 = 25, Mầm 2 = 25, Chồi 1 = 30, Lá 1 = 35 (135 total).
- Effective dates: start date inclusive, end date = first day no longer effective. The only exception is standing pick-up authorization (QT-HS-05), shown as an inclusive "Đến ngày" and stored as +1 day.
- Key cross-process flow: NV08 lượt đón is the only source of "Có mặt" in NV03 (08:30 snapshot for NV07, 09:00 daily lock, later changes via approved adjustment). NV06 reconciles meal fees from NV03 locked attendance (QT-HP-05, QT-DD-07). NV09 reports are built from confirmed data and the school-wide summary uses approved versions only.
- Every process file starts with the same source statement (simulated scenario, no direct fieldwork). No form is real; do not describe simulated content as collected from a real school. The lecturer allows simulated forms in place of real ones, so checklist 3.1 "biểu mẫu thật" is met by the simulated appendix (README §1).

## Grading reference

`Checklist_BTL_HTTTQL_v2026 (1).xlsx`, sheet "Nhóm 02 người", is the grading sheet (it is the MI4090 OOP course sheet applied to an HTTTQL topic). The quotas used when planning analysis and design for a 2-person team: ≥6 BFD level-2 branches (≥3 per member), ≥8 use cases (≥2 crossing TV1↔TV2), ≥9 forms (≥4 master-detail), ≥5 reports (≥1 cross-subsystem summary), ≥13 entities, ≥11 3NF tables (≥3 n–n, ≥2 FKs linking the two members' parts), ≥8 business rules (≥4 per member, ≥2 cross), ≥3 RBAC roles, ≥26 tests, ≥120 seed rows. The guide PDF, pages 5–7, defines the survey outputs (forms, reports, data, processes; 4W+1H).

## Working on Windows

- Files are UTF-8 without BOM and use CRLF line endings; keep both when writing files.
- To read a file from another branch without checking it out, set UTF-8 output first or Vietnamese text is garbled: `[Console]::OutputEncoding=[Text.Encoding]::UTF8; git show origin/survey/member-1:docs/survey/README.md`.
- PowerShell `>` redirection corrupts binary output (the PDF and XLSX). Use `cmd /c "git show <rev>:<path> > <file>"` instead.
- In Python started with `-I`, `PYTHONIOENCODING` is ignored; call `sys.stdout.reconfigure(encoding='utf-8')` before printing Vietnamese (for example when dumping the checklist with openpyxl).

## Keeping this file current

- After a session that changes the repository, update this file when the work introduced a durable convention, cross-file rule, structure change or project-state change (phase, branches, new document types). Edit the relevant section in place; do not append a session log or repeat what the files and git history already show.
- Where it is set up, a local hook (not shared through git) enforces this: `.claude/settings.local.json` runs `.claude/hooks/claude-md-reminder.ps1` at session start and at every stop. When the repository state (HEAD and working tree, excluding `CLAUDE.md` and `.claude/`) changed during the turn, the hook asks Claude once to review and update this file. Both paths are git-ignored.

## Mandatory Boundary Conditions & Edge Case Testing

Boundary conditions and edge cases are HIGH-PRIORITY areas during every code audit because they are common sources of hidden logic errors.

Do not perform only normal-case testing. Actively identify and examine as many relevant edge cases as possible for every function, method, module, and execution flow.

### Systematic Boundary Analysis

For every input, parameter, variable, condition, and constraint, identify its valid range and boundary values.

Explicitly examine:
- Minimum and maximum valid values.
- Values immediately below, exactly at, and immediately above each boundary.
- Zero, negative values, and positive values where applicable.
- Empty input, single-element input, and maximum-size input.
- Missing, null, invalid, or unexpected input.
- Duplicate values and conflicting data.
- Extremely large or small values.
- Incorrect formats and malformed data.
- Values that cause integer overflow, underflow, precision loss, or division by zero where applicable.

Do not assume that a condition works correctly just because normal input works.

### Condition and Branch Coverage

For every conditional statement and logical expression:
- Examine both TRUE and FALSE branches.
- Check compound conditions, including AND, OR, and NOT.
- Test cases where only one condition is true while the others are false.
- Check equality, strict inequality, and off-by-one errors.
- Examine nested conditions and conditions with overlapping ranges.
- Verify loop initialization, termination, iteration count, and array or collection indexing.

Ensure that boundary values cannot cause incorrect branching, skipped iterations, infinite loops, or out-of-range access.

### Data Structure and Algorithm Edge Cases

When auditing data structures and algorithms, examine:
- Empty structures and structures containing only one element.
- Insertion, deletion, searching, and updating at the beginning, middle, and end.
- Duplicate elements and missing elements.
- Already sorted, reverse-sorted, and randomly ordered data.
- Degenerate or worst-case input.
- Capacity limits and resizing behavior.
- Structural invariants before and after operations.
- Correctness when operations are performed repeatedly or in unusual sequences.

Pay special attention to off-by-one errors, invalid indices, incorrect loop boundaries, and state corruption.

### State Transitions and Interaction Edge Cases

Check unusual sequences of operations, including:
- Repeated operations.
- Operations performed in an unexpected order.
- Invalid state transitions.
- Partially completed operations.
- Failed operations followed by retries.
- Empty, incomplete, or inconsistent states.
- Interactions between multiple modules that may expose hidden edge cases.

### Testing Requirements

- Derive edge cases from the actual project logic and business rules, not just from generic examples.
- Create or execute tests for important boundary conditions whenever possible.
- Use equivalence partitioning and boundary value analysis to select representative test cases.
- Use combinations of inputs when multiple conditions can interact to produce bugs.
- Prioritize high-risk boundaries and branches that have not been adequately tested.
- Never claim that edge cases have been fully covered if some relevant cases remain untested.
- Record tested and untested boundary conditions in docs/AUDIT_LOG.md.

### Strict Edge Case Verification

A function must not be considered fully verified merely because it works with typical inputs.

Before concluding an audit:
- Ensure that important minimum and maximum boundaries have been examined.
- Ensure that invalid and unexpected inputs have been considered.
- Ensure that important conditional branches have been tested or rigorously analyzed.
- Ensure that edge cases involving interactions between modules have been considered.
- Explicitly disclose any edge cases that could not be verified.

Finding and verifying edge-case bugs takes priority over quickly declaring that the project has no remaining issues.
