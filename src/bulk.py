"""Điều phối nhập lô qua các dịch vụ nghiệp vụ và giao dịch SQLite của ứng dụng."""
import hashlib
import hmac
import json
import secrets

from .infrastructure.exporters import ExporterFactory
from .infrastructure.importers import CellError, ExcelNumber, decode_file, read_rows
from .shared.commands import APPROVED, DRAFT, END, START, FieldSpec
from .shared.errors import AppError, NotFound, ValidationError, allowed, valid
from .shared.text import plain
from .tv1.domain.catalog import CATALOG_KINDS
from .tv1.domain.placement import ATTENDING_KINDS, PlacementChange, PlacementTimeline
from .tv1.services.catalog import entry_end

CONTACT = ("ho_ten_giam_ho", "quan_he", "sdt", "dinh_danh_giam_ho")
PAPER = ("loai_giay", "moc_nop", "doi_chieu", "hen_bo_sung", "ngay_nhan")
# Dòng nhập dùng cùng dịch vụ với biểu mẫu hồ sơ lẻ; lỗi của dịch vụ đổi về tên cột trong tệp.
INTAKE_COLUMNS = {"ma": "ma_dot", "dot": "ma_dot", "tre": "ma_tre", "giay_to": "loai_giay",
                  "khac_tre": "ho_ten"}
KINDS = {
    "intakes": ("04", "vp", "Hồ sơ trẻ, giám hộ và giấy tờ", (
        ("che_do", "Chế độ", ("Mới", "Tái nhập")), ("ma_tre", "Mã trẻ"),
        ("ho_ten?", "Họ tên trẻ"), ("ngay_sinh?", "Ngày sinh", "date"), ("dinh_danh?", "Định danh trẻ"),
        ("ma_dot", "Mã đợt"), ("kenh?", "Kênh", ("Trực tiếp", "Trực tuyến")),
        ("ngay_du_kien?", "Ngày học dự kiến", "date"), ("ho_ten_giam_ho?", "Họ tên giám hộ"),
        ("quan_he?", "Quan hệ"), ("sdt?", "Điện thoại"), ("dinh_danh_giam_ho?", "Định danh giám hộ"),
        ("loai_giay?", "Loại giấy tờ"), ("moc_nop?", "Mốc nộp", "date"),
        ("doi_chieu?", "Đối chiếu", ("Thiếu", "Đã đối chiếu")), ("hen_bo_sung?", "Hẹn bổ sung", "date"),
        ("ngay_nhan?", "Ngày nhận", "date"),
    )),
    "placements": ("05", "vp", "Xếp lớp hàng loạt", (
        ("ma_tre", "Mã trẻ"), ("ma_lop", "Mã lớp"), ("loai", "Loại xếp lớp", ATTENDING_KINDS),
        START, END, ("ly_do", "Lý do"),
    )),
    "catalog": ("02", "bgh deputy kt", "Danh mục hàng loạt", (
        ("loai", "Loại danh mục", CATALOG_KINDS), ("ma", "Mã"), ("gia_tri", "Giá trị"), START, END,
        ("chi_tieu?", "Chỉ tiêu báo cáo"), ("bo_phan?", "Bộ phận"), ("pham_vi?", "Phạm vi"),
        ("ky?", "Kỳ báo cáo", "month"), ("han_gui?", "Hạn gửi", "date"),
    )),
    "holidays": ("03", "bgh deputy", "Lịch nghỉ hàng loạt", (
        ("ma", "Mã lịch nghỉ"), ("gia_tri", "Tên lịch nghỉ"), START, END,
    )),
}


def batch_types(screen, role):
    return [{"key": key, "title": title} for key, (panel, roles, title, _) in KINDS.items()
            if screen == panel and role in roles.split()]


def _profile(screen, kind, actor):
    profile = KINDS.get(kind)
    if profile is None or profile[0] != screen:
        raise NotFound("Mẫu nhập không tồn tại trên màn hình này.")
    allowed(actor.role in profile[1].split(), "Vai trò không có quyền nhập dữ liệu này.")
    return profile[2], [FieldSpec(*field) for field in profile[3]]


def _issue(row, column, reason):
    return {"row": row, "column": column, "reason": str(reason)}


class RowIssue(ValidationError):
    def __init__(self, column, message):
        super().__init__(message, field=column)
        self.column = column


def _check(condition, column, message):
    if not condition:
        raise RowIssue(column, message)


class BatchRollback(Exception):
    def __init__(self, preview):
        self.preview = preview


REFERENCE_TABLES = {
    "intakes": ("TRE", "DOT_TIEP_NHAN", "GIAY_TO_TIEP_NHAN", "NGUOI_LIEN_HE", "GIAM_HO", "LICH_SU_XEP_LOP"),
    "placements": ("TRE", "DOT_TIEP_NHAN", "GIAY_TO_TIEP_NHAN", "LOP", "HIEU_LUC_LOP", "LICH_SU_XEP_LOP"),
    "catalog": ("DANH_MUC", "NGAY_LOP", "KY_THU", "BANG_PHAI_THU", "KHOAN_PHAI_THU"),
    "holidays": ("DANH_MUC", "NGAY_LOP", "KY_THU", "BANG_PHAI_THU", "KHOAN_PHAI_THU"),
}


class BulkImport:
    def __init__(self):
        self._key = secrets.token_bytes(32)

    def template(self, screen, kind, actor, extension):
        title, fields = _profile(screen, kind, actor)
        exporter = ExporterFactory.create(extension)
        columns = [(field.name, field.name) for field in fields]
        return f"mau-{kind}.{extension}", exporter.content_type, exporter.export(title, columns, [])

    def run(self, scope, actor, screen, kind, payload, commit=False):
        _, fields = _profile(screen, kind, actor)
        extension, raw = decode_file(payload)
        context = json.dumps([actor.id, actor.role, actor.stamp, screen, kind, extension]).encode()
        token = hmac.new(self._key, context + b"\0" + hashlib.sha256(raw).digest(), "sha256").hexdigest()
        reference = json.dumps(scope.sql.table_snapshot(REFERENCE_TABLES[kind]), ensure_ascii=False).encode()
        revision = hmac.new(self._key, reference, "sha256").hexdigest()
        preview_token = token + "." + revision
        supplied = payload.get("preview")
        if commit:
            valid(isinstance(supplied, str) and supplied.isascii() and "." in supplied
                  and hmac.compare_digest(supplied.split(".", 1)[0], token),
                  "Hãy xem trước đúng tệp trước khi xác nhận.")
        header, *rows = read_rows(extension, raw)
        columns, issues = self._columns(fields, *header)
        preview = {"total": len(rows), "rows": [], "errors": issues, "saved": 0}
        if not issues:
            self._process(scope, actor, kind, columns, rows, preview)
        if commit and not issues and not hmac.compare_digest(supplied, preview_token):
            issues.append(_issue(header[0], "Dữ liệu nền", "Dữ liệu nền đã đổi. Hãy xem trước lại."))
        if issues or not commit:
            if not issues:
                preview["preview"] = preview_token
            raise BatchRollback(preview)
        preview["saved"] = len(rows)
        return preview

    @staticmethod
    def _columns(fields, number, values):
        by_name = {field.name: field for field in fields}
        columns = {}
        errors = []
        for index, value in enumerate(values):
            name = str(value or "").strip()
            if name not in by_name or name in columns:
                errors.append(_issue(number, name or f"Cột {index + 1}", "Tên cột không hợp lệ hoặc bị lặp."))
            else:
                columns[name] = (index, by_name[name])
        for field in fields:
            if field.required and field.name not in columns:
                errors.append(_issue(number, field.name, "Thiếu cột bắt buộc trong mẫu."))
        return columns, errors

    def _process(self, scope, actor, kind, columns, rows, preview):
        seen = {}
        drafts = []
        for number, cells in rows:
            values, errors = self._clean(number, columns, cells)
            if errors:
                preview["errors"].extend(errors)
                continue
            try:
                self._deduplicate(kind, values, number, seen)
                with scope.sql.savepoint("dong_nhap"):
                    if kind == "intakes":
                        drafts.append(self._intake(scope, actor, values))
                    elif kind == "placements":
                        self._placement(scope, actor, values)
                    else:
                        self._catalog(scope, actor, values, kind == "holidays")
            except RowIssue as error:
                preview["errors"].append(_issue(number, error.column, error))
            except AppError as error:
                if error.status >= 500:
                    raise
                column = INTAKE_COLUMNS.get(error.field, error.field) if kind == "intakes" else None
                if column not in columns:
                    column = {"intakes": "ma_tre", "placements": "ma_lop"}.get(kind, "ma")
                preview["errors"].append(_issue(number, column, error))
            else:
                summary = {key: values[key] for key in ("ma_tre", "ma_dot", "ma_lop", "ma", "loai", "che_do",
                           "ho_ten", "ho_ten_giam_ho", "quan_he", "loai_giay", "gia_tri", "tu_ngay", "den_ngay")
                           if key in values}
                preview["rows"].append({"row": number, **summary})
        # Mục còn thiếu tính sau dòng cuối, vì các dòng cùng mã đợt cùng bổ sung một hồ sơ nháp.
        repository = scope.children.children
        for row, key in zip(preview["rows"], drafts):
            row["con_thieu"] = repository.intake_checklist(key, actor.day).text() or "Đủ, có thể trình duyệt"

    @staticmethod
    def _clean(number, columns, cells):
        values, errors = {}, []
        if len(cells) > max(index for index, _ in columns.values()) + 1:
            errors.append(_issue(number, "Cột thừa", "Có dữ liệu ngoài tiêu đề."))
        for key, (index, field) in columns.items():
            value = cells[index] if index < len(cells) else None
            try:
                if isinstance(value, CellError):
                    raise ValidationError(str(value))
                if isinstance(value, ExcelNumber) and field.kind == "date":
                    try:
                        value = value.as_date()
                    except (ValueError, OverflowError) as error:
                        raise ValidationError("Ngày Excel không hợp lệ.") from error
                elif isinstance(value, ExcelNumber) and key in {"sdt", "dinh_danh", "dinh_danh_giam_ho"}:
                    raise ValidationError("Định dạng ô là văn bản để giữ đúng chữ số đầu.")
                cleaned = field.clean(value)
                if cleaned is not None:
                    values[key] = cleaned
            except ValidationError as error:
                errors.append(_issue(number, key, error))
        return values, errors

    @staticmethod
    def _deduplicate(kind, data, row, seen):
        if kind == "intakes":
            BulkImport._same_record(data, row, seen)
        elif kind == "placements":
            key = ("ma_tre", plain(data["ma_tre"]))
            first = seen.setdefault(key, row)
            if first != row:
                raise RowIssue("ma_tre", f"Trùng với dòng {first} trong tệp.")
        if kind == "intakes" and all(data.get(key) for key in CONTACT):
            contact = ("giam_ho", data["dinh_danh_giam_ho"])
            identity = (plain(data["ho_ten_giam_ho"]), data["sdt"])
            previous, first = seen.setdefault(contact, (identity, row))
            if identity != previous:
                column = "ho_ten_giam_ho" if identity[0] != previous[0] else "sdt"
                raise RowIssue(column, f"Cùng định danh giám hộ nhưng thông tin khác dòng {first}.")

    @staticmethod
    def _same_record(data, row, seen):
        """Các dòng cùng mã đợt là cùng một hồ sơ: dòng sau bổ sung giám hộ hoặc giấy tờ, thông tin trẻ
        và đợt nếu ghi lại phải khớp dòng trước. Mỗi trẻ chỉ có một hồ sơ trong tệp."""
        def value_key(column, value):
            return plain(value) if column in ("ma_tre", "ho_ten") else value

        dot, child = plain(data["ma_dot"]), plain(data["ma_tre"])
        owners = [("ma_tre", ("tre", child), dot)]
        if data["che_do"] == "Mới" and data.get("ho_ten") and data.get("ngay_sinh"):
            owners.append(("ho_ten", ("ho_ten", plain(data["ho_ten"]), data["ngay_sinh"]), child))
        if data.get("dinh_danh"):
            owners.append(("dinh_danh", ("dinh_danh", data["dinh_danh"]), child))
        shared = [(column, value_key(column, data[column])) for column in
                  ("ma_tre", "che_do", "ho_ten", "ngay_sinh", "dinh_danh", "kenh", "ngay_du_kien") if data.get(column)]
        group = seen.get(("dot", dot), {})
        for column, value in shared:
            if column in group and group[column][0] != value:
                raise RowIssue(column, f"Khác dòng {group[column][1]} cùng mã đợt.")
        for column, key, owner in owners:
            if key in seen and seen[key][0] != owner:
                raise RowIssue(column, f"Trùng với dòng {seen[key][1]} trong tệp.")
        group = seen.setdefault(("dot", dot), {})
        for column, value in shared:
            group.setdefault(column, (value, row))
        for _, key, owner in owners:
            seen.setdefault(key, (owner, row))

    @staticmethod
    def _intake(scope, actor, data):
        """Một dòng tạo hồ sơ nháp, hoặc bổ sung vào đúng hồ sơ nháp cùng mã đợt (dòng trước trong tệp hoặc
        lần nhập trước). Hồ sơ còn thiếu vẫn lưu; Văn phòng mở lại hồ sơ để bổ sung và trình duyệt."""
        repo = scope.children.children
        reentry = data["che_do"] == "Tái nhập"
        payload = {key: data[key] for key in ("ho_ten", "ngay_sinh", "dinh_danh", "kenh", "ngay_du_kien", *CONTACT)
                   if data.get(key)}
        payload["ma"] = data["ma_dot"]
        draft = repo.intake_by_code(data["ma_dot"])
        if draft:
            _check(draft["trang_thai"] == DRAFT, "ma_dot", "Mã đợt đã trình duyệt hoặc đã có quyết định.")
            _check(plain(repo.child(draft["tre"])["ma"]) == plain(data["ma_tre"]), "ma_tre",
                   "Mã trẻ khác hồ sơ nháp cùng mã đợt.")
            _check((draft["ly_do"] == "Tái nhập") == reentry, "che_do", "Chế độ khác hồ sơ nháp cùng mã đợt.")
            payload["dot"] = draft["id"]
            if not reentry:
                payload["ma_tre"] = data["ma_tre"]
        else:
            child = repo.child_by_code(data["ma_tre"])
            _check(bool(child) == reentry, "ma_tre",
                   "Tái nhập cần mã hồ sơ đã có." if reentry else "Mã trẻ đã có trong SQLite.")
            # Nhập theo tệp không có bước Văn phòng xác nhận từng trẻ (UC-11 bước 2) nên không tự cho qua.
            suspects = [] if reentry or not data.get("ho_ten") or not data.get("ngay_sinh") else (
                repo.same_name_children(data["ho_ten"], data["ngay_sinh"]))
            _check(not suspects, "ho_ten", "Nghi trùng hồ sơ: " + ", ".join(row["ma"] for row in suspects) +
                   " có cùng họ tên và ngày sinh. Nếu là trẻ khác, lập hồ sơ riêng ở MH-04 để ghi kết quả đối chiếu.")
            payload["tre" if reentry else "ma_tre"] = child["id"] if reentry else data["ma_tre"]
        if any(data.get(key) for key in PAPER):
            for key in ("loai_giay", "moc_nop", "doi_chieu"):
                _check(data.get(key), key, "Cần loại giấy tờ, mốc nộp và đối chiếu khi nhập giấy tờ.")
            payload["giay_to"] = [{"loai": data["loai_giay"], **{key: data[key] for key in PAPER[1:] if data.get(key)}}]
        return scope.children.save_intake(actor, payload)["id"]

    @staticmethod
    def _placement(scope, actor, data):
        service, children = scope.placement, scope.children.children
        repo = service.placements
        child = children.child_by_code(data["ma_tre"])
        group = repo.class_by_code(data["ma_lop"])
        _check(child, "ma_tre", "Không tìm thấy mã trẻ.")
        _check(group, "ma_lop", "Không tìm thấy mã lớp.")
        _check(not repo.pending_for(child["id"]), "ma_tre", "Trẻ đã có biến động chờ duyệt.")
        _check(not data.get("den_ngay") or data["tu_ngay"] <= data["den_ngay"], "den_ngay", "Ngày kết thúc trước ngày bắt đầu.")
        _check(data["loai"] != "Chuyển lớp" or not data.get("den_ngay"), "den_ngay",
               "Chuyển lớp có hiệu lực đến biến động tiếp theo.")
        change = PlacementChange(data["loai"], group, data["tu_ngay"], data.get("den_ngay"))
        term = repo.active_class_term(group, change.start)
        _check(term, "ma_lop", "Lớp chưa hoạt động vào ngày hiệu lực.")
        current = repo.active_placement(child["id"], change.start)
        if change.kind == "Chuyển lớp":
            _check(current and current["lop"] != group, "ma_lop", "Chuyển lớp cần lớp đích khác lớp hiện tại.")
        if change.needs_intake:
            _check(not current, "ma_tre", "Trẻ đang có lớp hiệu lực.")
            intake = children.latest_intake_before(child["id"], change.start)
            _check(intake and intake["trang_thai"] == APPROVED and children.papers_complete(intake["id"], change.start),
                   "ma_tre", "Trẻ chưa đủ điều kiện tiếp nhận và giấy tờ.")
        following = repo.next_approved_start(child["id"], change.start, PlacementTimeline.independent_kind(change.kind))
        _check(following != change.start, "tu_ngay", "Trẻ đã có biến động được duyệt cùng ngày.")
        end = PlacementTimeline.end_before_next(change.start, following, change.end) or change.end
        try:
            service.approval.check_capacity(group, child["id"], change.start, end, include_pending=True)
        except AppError as error:
            if error.status >= 500:
                raise
            raise RowIssue("ma_lop", str(error)) from error
        service.submit(actor, {"tre": child["id"], "lop": group, "loai": change.kind, "tu_ngay": change.start,
                              "den_ngay": data.get("den_ngay"), "ly_do": data["ly_do"]})

    @staticmethod
    def _catalog(scope, actor, data, holiday_only):
        if holiday_only:
            data = dict(data, loai="Lịch nghỉ")
        kind, start = data["loai"], data["tu_ngay"]
        _check(actor.is_management or kind in ("Biểu phí", "Loại miễn giảm"), "loai", "Ngoài phạm vi danh mục.")
        _check(not data.get("den_ngay") or start <= data["den_ngay"], "den_ngay", "Ngày kết thúc trước ngày bắt đầu.")
        end = entry_end(data)
        repo = scope.catalog.catalog
        if kind == "Lịch nghỉ":
            _check(not repo.holiday_overlap(start, end), "tu_ngay", "Lịch nghỉ chồng với dòng trong lô hoặc SQLite.")
            warning = scope.catalog.impact.warning(start, end)
            _check(not warning, "tu_ngay", warning)
        _check(not repo.import_overlap(kind, data["ma"], start, end), "ma", "Trùng hoặc chồng hiệu lực với lô hoặc SQLite.")
        try:
            scope.catalog.create_entry(actor, data)
        except ValidationError as error:
            raise RowIssue(error.field or "gia_tri", str(error)) from error
