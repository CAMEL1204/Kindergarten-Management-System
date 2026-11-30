"""Điều phối nhập lô qua các dịch vụ nghiệp vụ và giao dịch SQLite của ứng dụng."""
import hashlib
import hmac
import json
import secrets
import unicodedata

from .infrastructure.exporters import ExporterFactory
from .infrastructure.importers import CellError, ExcelNumber, decode_file, read_rows
from .shared.commands import END, START, FieldSpec
from .shared.errors import AppError, NotFound, ValidationError, allowed, valid
from .tv1.domain.catalog import CATALOG_KINDS
from .tv1.domain.placement import ATTENDING_KINDS, PlacementChange, PlacementTimeline
from .tv1.services.catalog import entry_end

CONTACT = ("ho_ten_giam_ho", "quan_he", "sdt", "dinh_danh_giam_ho")
KINDS = {
    "intakes": ("04", "vp", "Hồ sơ trẻ và giám hộ", (
        ("che_do", "Chế độ", ("Mới", "Tái nhập")), ("ma_tre", "Mã trẻ"),
        ("ho_ten?", "Họ tên trẻ"), ("ngay_sinh?", "Ngày sinh", "date"), ("dinh_danh?", "Định danh trẻ"),
        ("ma_dot", "Mã đợt"), ("kenh", "Kênh", ("Trực tiếp", "Trực tuyến")),
        ("ngay_du_kien", "Ngày học dự kiến", "date"), ("ho_ten_giam_ho?", "Họ tên giám hộ"),
        ("quan_he?", "Quan hệ"), ("sdt?", "Điện thoại"), ("dinh_danh_giam_ho?", "Định danh giám hộ"),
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


def _normalize(value):
    return unicodedata.normalize("NFC", value).casefold()


def _issue(row, column, reason):
    return {"row": row, "column": column, "reason": str(reason)}


class RowIssue(ValidationError):
    def __init__(self, column, message):
        super().__init__(message)
        self.column = column


def _check(condition, column, message):
    if not condition:
        raise RowIssue(column, message)


class BatchRollback(Exception):
    def __init__(self, preview):
        self.preview = preview


REFERENCE_TABLES = {
    "intakes": ("TRE", "DOT_TIEP_NHAN", "NGUOI_LIEN_HE", "GIAM_HO", "LICH_SU_XEP_LOP"),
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
        for number, cells in rows:
            values, errors = self._clean(number, columns, cells)
            if errors:
                preview["errors"].extend(errors)
                continue
            try:
                self._deduplicate(kind, values, number, seen)
                with scope.sql.savepoint("dong_nhap"):
                    if kind == "intakes":
                        self._intake(scope, actor, values)
                    elif kind == "placements":
                        self._placement(scope, actor, values)
                    else:
                        self._catalog(scope, actor, values, kind == "holidays")
            except RowIssue as error:
                preview["errors"].append(_issue(number, error.column, error))
            except AppError as error:
                if error.status >= 500:
                    raise
                preview["errors"].append(_issue(number, {"intakes": "ma_tre", "placements": "ma_lop"}.get(kind, "ma"), error))
            else:
                summary = {key: values[key] for key in ("ma_tre", "ma_dot", "ma_lop", "ma", "loai", "che_do",
                           "ho_ten", "ho_ten_giam_ho", "quan_he", "gia_tri", "tu_ngay", "den_ngay") if key in values}
                preview["rows"].append({"row": number, **summary})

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
        keys = []
        if kind in {"intakes", "placements"}:
            keys.append(("ma_tre", _normalize(data["ma_tre"])))
        if kind == "intakes":
            keys.append(("ma_dot", _normalize(data["ma_dot"])))
            if data["che_do"] == "Mới" and data.get("ho_ten") and data.get("ngay_sinh"):
                keys.append(("ho_ten", (_normalize(data["ho_ten"]), data["ngay_sinh"])))
            if data.get("dinh_danh"):
                keys.append(("dinh_danh", data["dinh_danh"]))
        collision = next(((key, seen[(key, value)]) for key, value in keys if (key, value) in seen), None)
        for key, value in keys:
            seen.setdefault((key, value), row)
        if collision:
            raise RowIssue(collision[0], f"Trùng với dòng {collision[1]} trong tệp.")
        if kind == "intakes" and all(data.get(key) for key in CONTACT):
            contact = ("giam_ho", data["dinh_danh_giam_ho"])
            identity = (_normalize(data["ho_ten_giam_ho"]), data["sdt"])
            previous, first = seen.setdefault(contact, (identity, row))
            if identity != previous:
                column = "ho_ten_giam_ho" if identity[0] != previous[0] else "sdt"
                raise RowIssue(column, f"Cùng định danh giám hộ nhưng thông tin khác dòng {first}.")

    @staticmethod
    def _intake(scope, actor, data):
        repo = scope.children.children
        child = repo.child_by_code(data["ma_tre"])
        reentry = data["che_do"] == "Tái nhập"
        _check(not repo.intake_code_exists(data["ma_dot"]), "ma_dot", "Mã đợt đã có trong SQLite.")
        _check(bool(child) == reentry, "ma_tre", "Tái nhập cần mã hồ sơ đã có." if reentry else "Mã trẻ đã có trong SQLite.")
        if reentry:
            for key in ("ho_ten", "ngay_sinh", "dinh_danh"):
                _check(not data.get(key) or data[key] == child[key], key, "Giá trị không khớp hồ sơ gốc.")
            _check(not repo.has_pending_intake(child["id"]), "ma_tre", "Trẻ đã có đợt tiếp nhận chờ duyệt.")
            _check(not scope.children.enrollment.active_placement(child["id"], data["ngay_du_kien"]),
                   "ngay_du_kien", "Trẻ đang có lớp hiệu lực vào ngày dự kiến.")
        else:
            for key in ("ho_ten", "ngay_sinh", *CONTACT):
                _check(data.get(key), key, "Bắt buộc với hồ sơ mới.")
            _check(data["ngay_sinh"] <= actor.day, "ngay_sinh", "Ngày sinh sau ngày nghiệp vụ.")
            _check(not repo.find_duplicate(data["ho_ten"], data["ngay_sinh"]), "ho_ten",
                   "Họ tên và ngày sinh trùng hồ sơ trong SQLite.")
        if data.get("dinh_danh") and not reentry:
            _check(not repo.child_by_identity(data["dinh_danh"]), "dinh_danh", "Định danh trẻ đã có trong SQLite.")
        result = scope.children.submit_intake(actor, {"tre": child["id"] if child else None, "ma": data["ma_dot"],
            "ma_tre": data["ma_tre"], "ho_ten": data.get("ho_ten"), "ngay_sinh": data.get("ngay_sinh"),
            "dinh_danh": data.get("dinh_danh"), "kenh": data["kenh"], "ngay_du_kien": data["ngay_du_kien"]})
        if not any(data.get(key) for key in CONTACT):
            return
        for key in CONTACT:
            _check(data.get(key), key, "Điền đủ thông tin giám hộ khi nhập liên hệ.")
        person = repo.contact_by_identity(data["dinh_danh_giam_ho"])
        first = not repo.has_current_main_guardian(result["tre"], actor.day)
        if person:
            _check(_normalize(person["ho_ten"]) == _normalize(data["ho_ten_giam_ho"]), "ho_ten_giam_ho",
                   "Họ tên khác người liên hệ có cùng định danh trong SQLite hoặc lô này.")
            link = repo.guardian_for_person(result["tre"], person["id"], actor.day)
            if person["sdt"] != data["sdt"]:
                _check(reentry and link, "sdt", "Điện thoại khác người liên hệ có cùng định danh.")
                scope.children.edit_contact(actor, {"id": person["id"], "ho_ten": person["ho_ten"],
                    "quan_he": person["quan_he"], "sdt": data["sdt"], "can_cu": "Đối chiếu tái nhập " + data["ma_dot"]})
            if link:
                _check(link["quan_he"] == data["quan_he"], "quan_he", "Quan hệ khác liên kết giám hộ hiện tại.")
            else:
                repo.add_guardian(result["tre"], person["id"], int(first), actor.day, data["quan_he"])
        else:
            scope.children.add_guardian(actor, {"tre": result["tre"], "chinh": int(first), "tu_ngay": actor.day,
                "ho_ten": data["ho_ten_giam_ho"], "quan_he": data["quan_he"], "sdt": data["sdt"],
                "dinh_danh": data["dinh_danh_giam_ho"]})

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
            _check(intake and intake["trang_thai"] == "Đã duyệt" and children.papers_complete(intake["id"], change.start),
                   "ma_tre", "Trẻ chưa đủ điều kiện tiếp nhận và giấy tờ.")
        following = repo.next_approved_start(child["id"], change.start)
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
            warning = repo.calendar_impacts(start, end)
            _check(not warning, "tu_ngay", warning)
        _check(not repo.import_overlap(kind, data["ma"], start, end), "ma", "Trùng hoặc chồng hiệu lực với lô hoặc SQLite.")
        if kind == "Loại báo cáo":
            for key in ("chi_tieu", "bo_phan", "pham_vi", "ky", "han_gui"):
                _check(data.get(key), key, "Bắt buộc với loại báo cáo.")
        try:
            scope.catalog.create_entry(actor, data)
        except ValidationError as error:
            raise RowIssue("gia_tri", str(error)) from error
