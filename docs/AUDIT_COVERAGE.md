# Ma trận coverage và thực thi audit

## Trạng thái

Quy ước dùng trong bảng là `VERIFIED`, `INSPECTED`, `BLOCKED`, `NOT APPLICABLE` và `ISSUE FOUND`. `VERIFIED` chỉ dùng khi có bằng chứng thực thi hoặc đối chiếu cụ thể.

| Mã phạm vi | Thành phần | Pass 1 | Pass 2 | Pass 3 | Test/evidence | Trạng thái |
| --- | --- | --- | --- | --- | --- | --- |
| C-01 | `src/shared/`, errors, dates, config, security, commands, events, contracts, approval | Đã kiểm tra từng module và branch chính | Đã đối chiếu với app/services/tests | Đã chạy ca biên input, ngày giờ, quyền và exception |  `test_shared_kernel.py`, `test_tv1_config.py`, `test_architecture.py` | VERIFIED |
| C-02 | `src/infrastructure/database.py`, `schema.py`, `exporters.py` | Đã kiểm tra transaction, SQL gateway, identifier và export | Đã đối chiếu schema, data repositories, API | Đã chạy rollback, FK, export lỗi và export có scope | `database/test_constraints.py`, `test_tv2_reports_export.py` | VERIFIED |
| C-03 | `src/tv1/domain/`, `data/`, `services/` | Đã kiểm tra rule và action | Đã đối chiếu TV2 contracts, schema và screens | Đã chạy boundary attendance, placement, meals, catalog, children | `test_tv1_*.py`, integration TV1, regression flows | VERIFIED |
| C-04 | `src/tv2/domain/`, `data/`, `services/` | Đã kiểm tra rule và action | Đã đối chiếu TV1 contracts, schema và screens | Đã chạy boundary staff, scheduling, handoff, billing, payments, reports | `test_tv2_*.py`, integration TV2, regression flows | VERIFIED |
| C-05 | `src/app.py`, `presentation/` | Đã kiểm tra route, scope và actor construction | Đã kiểm tra action catalog, RBAC, EventBus, rollback | Đã chạy route/role/body/Host/Origin/session cases | `test_architecture.py`, 4 HTTP integration tests, full suite | VERIFIED |
| C-06 | `database/schema_sqlite.sql` | Đã kiểm tra bảng, column, PK/FK/check/index/trigger | Đã đối chiếu ERD, DFD, repositories và seed | Đã chạy invalid FK, duplicate, dates, amounts, state transitions | `database/test_constraints.py` all pass | VERIFIED |
| C-07 | `database/seed_demo.sql` và DB dựng từ seed | Đã kiểm kê dữ liệu và trạng thái | Đã đối chiếu screen-map, reports và test fixtures | Đã kiểm tra volume, duplicate, cross-workflow data | 133 rows, seed volume test | VERIFIED |
| C-08 | `prototype/` 14 màn hình và shared JS | Đã kiểm tra HTML/JS structure và actions | Đã đối chiếu API keys, screen map, scenario source | Đã chạy syntax and recorded UI checks in AUDIT_LOG | `node --check`, historical UI audit entries | INSPECTED |
| C-09 | BFD, DFD, ERD, use cases, traceability | Đã kiểm tra element-level records | Đã cross-check codes, flows, stores, schema and code | Đã challenge date, capacity, approval and data-owner boundaries | `docs/AUDIT_LOG.md`, cross-reference checks | ISSUE FOUND |
| C-10 | Survey and forms | Đã kiểm tra process rows, fields and forms | Đã đối chiếu UC, ERD, DFD, screen-map | Đã review business-boundary statements | `docs/AUDIT_LOG.md`, document cross-check | INSPECTED |
| C-11 | `docs/design/` | Đã kiểm tra screen map and design tokens | Đã đối chiếu prototype, actions and scenario | Đã review state/date/accessibility constraints | `docs/AUDIT_LOG.md`, prototype checks | INSPECTED |
| C-12 | README, CLAUDE, config and reference artifacts | Đã kiểm tra run instructions and constraints | Đã đối chiếu commands and actual test results | Đã challenge stale counts and environment assumptions | command execution and file inventory | VERIFIED |

## Test execution matrix

| Test ID | Category | Preconditions | Expected | Actual | Status |
| --- | --- | --- | --- | --- | --- |
| T-01 | Functional/unit | Python 3.11, standard library | All unit tests pass | 163/163 pass | VERIFIED |
| T-02 | Database/integrity | Rebuilt demo DB | Integrity, FK and domain constraints pass | All checks pass | VERIFIED |
| T-03 | Integration | Demo DB and app composition root | Cross-subsystem workflows commit or rollback consistently | Passed | VERIFIED |
| T-04 | HTTP/API | Localhost socket available | Routes, RBAC, body limits, Host/Origin and export behave as specified | Passed | VERIFIED |
| T-05 | Boundary/adversarial | Invalid and boundary inputs | Invalid states rejected without partial writes | Passed by unit/integration/constraint suites | VERIFIED |
| T-06 | Syntax/build | Python and Node runtimes | All files parse | `compileall` and `node --check` pass | VERIFIED |
| T-07 | UI visual/accessibility | Browser, screen reader, print and Excel available | Visual and assistive behavior matches design | Partial evidence only | BLOCKED |
| T-08 | Load/performance | Representative large dataset and load harness | Latency/resource limits measured | Not executed | BLOCKED |

## Findings linkage

- Historical findings C-01–C-29 and D-01–D-05 are recorded in `docs/AUDIT_LOG.md` with location and verification history.
- Open document/model findings A-09, A-10, A-11, A-12, A-15, A-16, A-18, A-19 and A-20 remain explicitly unresolved there.
- No new confirmed defect was found by the current full executable regression.

## Remaining limitations

Blocked items are environment-dependent and have not been marked Passed. The audit remains reproducible from the commands in `AUDIT_REPORT.md` and the repository README.
