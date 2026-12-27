"""NV01 - Dịch vụ hồ sơ trẻ và tiếp nhận (MH-04)."""
from ...shared.approval import ApprovalWorkflow
from ...shared.commands import (APPROVED, CHILD, DECISION, DRAFT, END, GV, PENDING, REJECTED, START, RowsField,
                                action, id_field)
from ...shared.dates import next_day
from ...shared.errors import StaleState, rule, valid
from ...shared.security import require_active_child
from ..domain.children import (BirthdateChange, CareNote, DuplicateReview, GuardianLink, IntakeChecklist,
                               IntakeRequest, StandingAuthorization, guardian_entry, same_name)

INTAKE_REQUIRED = (("ma", "Mã đợt"), ("kenh", "Kênh"), ("ngay_du_kien", "Ngày học dự kiến"))
PAPER_KEYS = ("loai", "moc_nop", "doi_chieu", "hen_bo_sung", "ngay_nhan")


class IntakeApproval(ApprovalWorkflow):
    """Quyết định tiếp nhận theo QT-HS-01; từ chối phải ghi lý do."""

    def __init__(self, children):
        self.children = children

    def load(self, record_id):
        return self.children.intake(record_id)

    def creators(self, record):
        return record["nguoi_lap"], record["nguoi_trinh"]

    def before_approve(self, actor, record):
        checklist = self.children.intake_checklist(record["id"], actor.day)
        rule(checklist.complete, "Còn thiếu: " + checklist.text() + ". Bổ sung trước khi duyệt tiếp nhận.")

    def save(self, actor, record, status, reason):
        values = {"trang_thai": status, "nguoi_duyet": actor.id, "luc_duyet": actor.stamp}
        if reason:
            values["ly_do"] = reason
        self.children.decide_intake(record["id"], **values)


class BirthdateApproval(ApprovalWorkflow):
    """Duyệt sửa ngày sinh: ghi lịch sử trước, chỉ sửa TRE khi giá trị gốc còn nguyên."""

    status_field = "ket_qua"

    def __init__(self, children):
        self.children = children

    def load(self, record_id):
        return self.children.history(record_id)

    def check_scope(self, actor, record):
        BirthdateChange.ensure_reviewable(record)

    def creators(self, record):
        return (record["nguoi_de_nghi"],)

    def save(self, actor, record, status, reason):
        approved = status == APPROVED
        self.children.decide_history(record["id"], ket_qua=status, nguoi_duyet=actor.id, luc_duyet=actor.stamp,
                                     ly_do=reason, nguoi_thuc_hien=actor.id if approved else None,
                                     luc_thuc_hien=actor.stamp if approved else None)

    def after_decision(self, actor, record, approved):
        if approved:
            rule(record["gia_tri_de_nghi"] <= actor.day, "Ngày sinh đề nghị sau ngày nghiệp vụ.")
            BirthdateChange.ensure_unchanged(self.children.child(record["tre"])["ngay_sinh"], record["gia_tri_truoc"])
            self.children.set_birthdate(record["tre"], record["gia_tri_de_nghi"])


class MainGuardianApproval(BirthdateApproval):
    def check_scope(self, actor, record):
        rule(record["doi_tuong"] == "GIAM_HO" and record["truong"] == "chinh", "Đề nghị không thuộc thẩm quyền.")

    def after_decision(self, actor, record, approved):
        if approved:
            old = self.children.current_main(record["tre"], actor.day)
            new = self.children.guardian(int(record["gia_tri_de_nghi"]))
            rule((str(old["id"]) if old else None) == record["gia_tri_truoc"], "Giám hộ chính đã thay đổi.")
            rule(new["tu_ngay"] <= actor.day and (new["den_ngay"] is None or actor.day < new["den_ngay"]),
                 "Giám hộ được chọn không còn hiệu lực.")
            rule(not self.children.future_main(new["tre"], actor.day), "Đã có giám hộ chính theo lịch sau ngày này.")
            self.children.switch_main(old, new, actor.day)


class ChildService:
    def __init__(self, children, enrollment, trips):
        self.children, self.enrollment, self.trips = children, enrollment, trips
        self.intakes = IntakeApproval(children)
        self.birthdates = BirthdateApproval(children)
        self.main_guardians = MainGuardianApproval(children)

    def _record_change(self, actor, child, table, key, field, old, new, basis):
        return self.children.add_history(tre=child, doi_tuong=table, khoa_ban_ghi=key, truong=field,
            gia_tri_truoc=None if old is None else str(old), gia_tri_de_nghi="" if new is None else str(new),
            can_cu=basis, nguoi_de_nghi=actor.id, luc_de_nghi=actor.stamp, nguoi_thuc_hien=actor.id,
            luc_thuc_hien=actor.stamp, ket_qua=APPROVED)

    def _update(self, actor, table, row, child_ids, values, basis):
        changed = {key: value for key, value in values.items() if row[key] != value}
        for child in child_ids:
            for key, value in changed.items():
                self._record_change(actor, child, table, row["id"], key, row[key], value, basis)
        self.children.update_record(table, row["id"], changed)
        return {"id": row["id"]}

    def edit_child(self, actor, data):
        row = self.children.child(data["id"])
        values = {"ho_ten": data["ho_ten"]}
        if "dinh_danh" in data:
            values["dinh_danh"] = data["dinh_danh"]
        warning = None
        if data.get("khac_tre") or not same_name(row["ho_ten"], data["ho_ten"]):
            review = self._review_duplicates(data["ho_ten"], row["ngay_sinh"], data.get("dinh_danh") or row["dinh_danh"],
                                             data.get("khac_tre"), row["id"])
            self._log_review(actor, row["id"], review)
            warning = review.warning
        return self._with_warning(self._update(actor, "TRE", row, (row["id"],), values, data["can_cu"]), warning)

    def _review_duplicates(self, full_name, birthdate, identity, basis, exclude=0):
        return DuplicateReview(self.children.same_name_children(full_name, birthdate, exclude), identity, basis)

    def _log_review(self, actor, child, review):
        """Lưu kết quả đối chiếu trùng với căn cứ, người ghi và thời điểm (QT-HS-02)."""
        if review.basis:
            self._record_change(actor, child, "TRE", child, "doi_chieu_trung", None, review.finding, review.basis)

    @staticmethod
    def _with_warning(result, warning):
        return {**result, "warning": warning} if warning else result

    def edit_contact(self, actor, data):
        row = self.children.contact(data["id"])
        values = {key: data[key] for key in ("ho_ten", "quan_he", "sdt")}
        if "dinh_danh" in data:
            values["dinh_danh"] = data["dinh_danh"]
        self.children.log_contact_changes(actor.id, actor.stamp, row, values, data["can_cu"])
        return self._update(actor, "NGUOI_LIEN_HE", row, self.children.contact_children(row["id"]),
                            values, data["can_cu"])

    def edit_guardian(self, actor, data):
        row = self.children.guardian(data["id"])
        rule(row["tu_ngay"] <= actor.day and (not row["den_ngay"] or actor.day < row["den_ngay"]),
             "Chỉ sửa giám hộ còn hiệu lực.")
        return self._update(actor, "GIAM_HO", row, (row["tre"],), {"quan_he": data["quan_he"]}, data["can_cu"])

    def edit_paper(self, actor, data):
        row = self.children.paper(data["id"])
        values = {key: data.get(key) for key in ("loai", "moc_nop", "doi_chieu", "hen_bo_sung", "ngay_nhan")}
        rule(values["doi_chieu"] != "Đã đối chiếu" or values["ngay_nhan"], "Cần ngày nhận giấy tờ đã đối chiếu.",
             "ngay_nhan")
        return self._update(actor, "GIAY_TO_TIEP_NHAN", row, (row["tre"],), values, data["can_cu"])

    def request_main_guardian(self, actor, data):
        target = self.children.guardian(data["id"])
        rule(not target["chinh"] and target["tu_ngay"] <= actor.day
             and (not target["den_ngay"] or actor.day < target["den_ngay"]), "Chọn giám hộ phụ còn hiệu lực.")
        rule(not self.children.pending_main(target["tre"]), "Đã có đề nghị đổi giám hộ chính.")
        current = self.children.current_main(target["tre"], actor.day)
        return {"id": self.children.add_history(tre=target["tre"], doi_tuong="GIAM_HO", khoa_ban_ghi=target["id"],
            truong="chinh", gia_tri_truoc=str(current["id"]) if current else None, gia_tri_de_nghi=str(target["id"]),
            can_cu=data["can_cu"], nguoi_de_nghi=actor.id, luc_de_nghi=actor.stamp, ket_qua=PENDING)}

    def decide_main_guardian(self, actor, data):
        return self.main_guardians.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))

    # ---- Hồ sơ tiếp nhận: một biểu mẫu gồm thông tin trẻ, giám hộ và liên hệ, giấy tờ ----
    def save_intake(self, actor, data):
        """Lưu nháp: tạo hồ sơ mới, hoặc gắn phần bổ sung vào đúng hồ sơ nháp đang mở lại (dot)."""
        key, child, warning = self._save_intake(actor, data)
        return self._with_warning({"id": key, "tre": child,
                                   "con_thieu": list(self.children.intake_checklist(key, actor.day).items)}, warning)

    def submit_intake(self, actor, data):
        """Trình duyệt: lưu phần vừa nhập rồi chuyển Nháp sang Chờ duyệt khi đủ mục bắt buộc.

        Còn thiếu thì cả yêu cầu hoàn tác; người dùng bấm Lưu nháp để giữ phần đã nhập.
        """
        if set(data) - {"dot"}:
            key, child, warning = self._save_intake(actor, data)
        else:
            valid(data.get("dot"), "Chọn hồ sơ cần trình duyệt.", "dot")
            record = self._draft(data["dot"])
            key, child, warning = record["id"], record["tre"], None
        checklist = self.children.intake_checklist(key, actor.day)
        rule(checklist.complete, "Còn thiếu: " + checklist.text() +
             ". Bấm Lưu nháp để giữ phần đã nhập rồi bổ sung trước khi trình duyệt.")
        self.children.decide_intake(key, trang_thai=PENDING, nguoi_trinh=actor.id)
        return self._with_warning({"id": key, "tre": child, "con_thieu": []}, warning)

    def _draft(self, key):
        record = self.children.intake(key)
        if record["trang_thai"] != DRAFT:
            raise StaleState("Hồ sơ đã trình duyệt hoặc đã có quyết định. Chỉ hồ sơ nháp được bổ sung.", field="dot")
        return record

    def _save_intake(self, actor, data):
        if data.get("dot"):
            record = self._draft(data["dot"])
            valid(data.get("tre") in (None, record["tre"]), "Hồ sơ nháp thuộc trẻ khác.", "tre")
            key, child = record["id"], record["tre"]
            warning = self._revise_intake(actor, record, data)
        else:
            key, child, warning = self._open_intake(actor, data)
        basis = "Hồ sơ tiếp nhận " + self.children.intake(key)["ma"]
        self._attach_guardian(actor, child, data, basis)
        for paper in data.get("giay_to") or ():
            self._attach_paper(actor, key, paper, basis)
        return key, child, warning

    def _open_intake(self, actor, data):
        for field, label in INTAKE_REQUIRED:
            valid(data.get(field), f"Thiếu {label}.", field)
        rule(not self.children.intake_by_code(data["ma"]),
             "Mã đợt đã có. Mở lại hồ sơ đó từ danh sách để bổ sung.", "ma")
        request = IntakeRequest(data.get("tre"), data.get("ma_tre"), data.get("ho_ten"), data.get("ngay_sinh"))
        if request.reentry:
            row = self.children.child(request.child)
            self._ensure_same_child(row, data)
            self._ensure_single_open(request.child)
            rule(not self.enrollment.active_placement(request.child, data["ngay_du_kien"]),
                 "Trẻ đã có lịch học hiệu lực tại ngày dự kiến.", "ngay_du_kien")
            child, comparison, warning = request.child, request.comparison(row["ma"]), None
        else:
            self._check_new_child(actor, data["ma_tre"], data["ngay_sinh"], data.get("dinh_danh"))
            review = self._review_duplicates(data["ho_ten"], data["ngay_sinh"], data.get("dinh_danh"), data.get("khac_tre"))
            child = self.children.add_child(data["ma_tre"], data["ho_ten"], data["ngay_sinh"], data.get("dinh_danh"))
            self._log_review(actor, child, review)
            comparison, warning = review.result or request.comparison(), review.warning
        key = self.children.add_intake(nguoi_lap=actor.id, tre=child, ma=data["ma"], kenh=data["kenh"], ngay_dang_ky=actor.day,
                                       doi_chieu=comparison, ngay_du_kien=data["ngay_du_kien"], trang_thai=DRAFT,
                                       ly_do=request.reason())
        return key, child, warning

    def _revise_intake(self, actor, record, data):
        child = self.children.child(record["tre"])
        basis = "Bổ sung hồ sơ nháp " + record["ma"]
        new_child = not self.children.child_has_other_intake(child["id"], record["id"])
        comparison, warning = record["doi_chieu"], None
        if new_child:
            # Trẻ mới chỉ có hồ sơ này: thông tin trẻ còn sửa được cho đến khi trình duyệt.
            values = {"ma": data.get("ma_tre", child["ma"]), "ho_ten": data.get("ho_ten", child["ho_ten"]),
                      "ngay_sinh": data.get("ngay_sinh", child["ngay_sinh"])}
            if data.get("dinh_danh"):
                values["dinh_danh"] = data["dinh_danh"]
            if any(child[key] != value for key, value in values.items()):
                self._check_new_child(actor, values["ma"], values["ngay_sinh"], values.get("dinh_danh"), child["id"])
            # Họ tên và ngày sinh giữ nguyên thì kết quả đối chiếu đã ghi vẫn dùng được, không hỏi lại.
            moved = not same_name(child["ho_ten"], values["ho_ten"]) or child["ngay_sinh"] != values["ngay_sinh"]
            if data.get("khac_tre") or moved:
                review = self._review_duplicates(values["ho_ten"], values["ngay_sinh"],
                                                 values.get("dinh_danh") or child["dinh_danh"],
                                                 data.get("khac_tre"), child["id"])
                self._log_review(actor, child["id"], review)
                warning = review.warning
                if record["ly_do"] != IntakeRequest.REENTRY:
                    comparison = review.result or IntakeRequest.NEW
            self._update(actor, "TRE", child, (child["id"],), values, basis)
        else:
            self._ensure_same_child(child, data)
        changes = {key: data[key] for key, _ in INTAKE_REQUIRED if data.get(key) and data[key] != record[key]}
        if "ma" in changes:
            other = self.children.intake_by_code(changes["ma"])
            rule(not other or other["id"] == record["id"], "Mã đợt đã có ở hồ sơ khác.", "ma")
        if "ngay_du_kien" in changes and not new_child:
            rule(not self.enrollment.active_placement(child["id"], changes["ngay_du_kien"]),
                 "Trẻ đã có lịch học hiệu lực tại ngày dự kiến.", "ngay_du_kien")
        if comparison != record["doi_chieu"]:
            changes["doi_chieu"] = comparison
        self.children.update_record("DOT_TIEP_NHAN", record["id"], changes)
        return warning

    @staticmethod
    def _ensure_born(actor, birthdate):
        valid(birthdate <= actor.day, "Ngày sinh sau ngày nghiệp vụ.", "ngay_sinh")

    def _check_new_child(self, actor, code, birthdate, identifier, exclude=0):
        self._ensure_born(actor, birthdate)
        same_code = self.children.child_by_code(code)
        rule(not same_code or same_code["id"] == exclude,
             "Mã trẻ đã có. Nếu là trẻ cũ quay lại, chọn trẻ đã có hồ sơ (tái nhập).", "ma_tre")
        if identifier:
            same_identity = self.children.child_by_identity(identifier)
            rule(not same_identity or same_identity["id"] == exclude, "Định danh trẻ đã có ở hồ sơ khác.", "dinh_danh")

    @staticmethod
    def _ensure_same_child(row, data):
        """Tái nhập dùng lại hồ sơ gốc: thông tin trẻ nhập kèm (nếu có) phải khớp."""
        rule(not data.get("khac_tre"), "Trẻ tái nhập dùng lại hồ sơ cũ. Trẻ khác thì lập hồ sơ trẻ mới.", "khac_tre")
        checks = (("ma_tre", "ma", lambda a, b: a.casefold() == b.casefold()), ("ho_ten", "ho_ten", same_name),
                  ("ngay_sinh", "ngay_sinh", str.__eq__), ("dinh_danh", "dinh_danh", str.__eq__))
        for field, column, equal in checks:
            if data.get(field):
                rule(row[column] is not None and equal(data[field], row[column]),
                     "Giá trị không khớp hồ sơ gốc.", field)

    def _ensure_single_open(self, child, exclude=0):
        other = self.children.open_intake(child, exclude)
        rule(not other, "Trẻ đã có hồ sơ tiếp nhận " + (other["ma"] + " " + other["trang_thai"].lower() if other else "") +
             ". Mở lại hồ sơ đó để bổ sung.", "tre")

    def _attach_guardian(self, actor, child, data, basis):
        """Gắn giám hộ vào hồ sơ: dùng lại người liên hệ cùng định danh, người đầu tiên là giám hộ chính."""
        entry = guardian_entry(data)
        if entry is None:
            return
        person = self.children.contact_by_identity(entry["dinh_danh_giam_ho"])
        first = not self.children.has_current_main_guardian(child, actor.day)
        if person is None:
            self.add_guardian(actor, {"tre": child, "chinh": int(first), "tu_ngay": actor.day,
                                      "ho_ten": entry["ho_ten_giam_ho"], "quan_he": entry["quan_he"],
                                      "sdt": entry["sdt"], "dinh_danh": entry["dinh_danh_giam_ho"]})
            return
        rule(same_name(person["ho_ten"], entry["ho_ten_giam_ho"]),
             "Họ tên khác người liên hệ có cùng định danh.", "ho_ten_giam_ho")
        link = self.children.guardian_for_person(child, person["id"], actor.day)
        if person["sdt"] != entry["sdt"]:
            rule(link, "Điện thoại khác người liên hệ có cùng định danh. Sửa người liên hệ trước.", "sdt")
            self.edit_contact(actor, {"id": person["id"], "ho_ten": person["ho_ten"], "quan_he": person["quan_he"],
                                      "sdt": entry["sdt"], "can_cu": basis})
        if link:
            rule(link["quan_he"] == entry["quan_he"], "Quan hệ khác liên kết giám hộ hiện tại.", "quan_he")
        else:
            self.children.add_guardian(child, person["id"], int(first), actor.day, entry["quan_he"])

    def _attach_paper(self, actor, key, paper, basis):
        """Giấy tờ gắn vào đúng hồ sơ; dòng không có ID mà trùng loại thì cập nhật giấy tờ cùng loại đã có."""
        if not paper.get("id"):
            same_kind = self.children.paper_by_type(key, paper["loai"])
            if same_kind is None:
                self.add_paper(actor, {"dot": key, **paper})
                return
            paper = {**paper, "id": same_kind["id"], "loai": same_kind["loai"]}
        row = self.children.paper(paper["id"])
        rule(row["dot"] == key, "Giấy tờ thuộc hồ sơ khác.", "giay_to")
        self.edit_paper(actor, {**paper, "can_cu": basis})

    def decide_intake(self, actor, data):
        return self.intakes.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))

    def add_paper(self, actor, data):
        valid(data.get("doi_chieu") != IntakeChecklist.RECONCILED or data.get("ngay_nhan"),
              "Cần ngày nhận giấy tờ đã đối chiếu.", "ngay_nhan")
        return {"id": self.children.add_paper(**{key: data.get(key) for key in ("dot", *PAPER_KEYS)})}

    def authorize(self, actor, data, activation=None):
        period = StandingAuthorization(data["tu_ngay"], data["den_ngay"])
        guardian = self.children.guardian(data["giamHo"])
        self.children.contact(data["nguoiNhan"])
        rule(guardian["tu_ngay"] <= period.start and (not guardian["den_ngay"] or period.end <= guardian["den_ngay"]),
             "Thời hạn giấy phải nằm trong hiệu lực của giám hộ.")
        rule(not self.children.authorization_overlaps(guardian["tre"], data["nguoiNhan"], period.start,
                                                      period.end, actor.stamp),
             "Người nhận đã có giấy ủy quyền chồng hiệu lực cho trẻ.")
        values = dict(data, tu_ngay=period.start, den_ngay=period.end)
        if activation:
            values["luc_hieu_luc"] = activation
        return {"id": self.children.add_authorization(**values)}

    def revoke_authorization(self, actor, data):
        row = self.children.authorization(data["id"])
        StandingAuthorization.ensure_not_revoked(row["luc_thu_hoi"])
        rule(actor.day < row["den_ngay"], "Giấy ủy quyền đã hết hạn.")
        rule(not self.trips.authorization_used_after(row["id"], actor.stamp),
             "Có lượt trả đã dùng giấy kể từ thời điểm thu hồi.")
        self.children.revoke_authorization(data["id"], actor.stamp)
        child = self.children.guardian(row["giamHo"])["tre"]
        self._record_change(actor, child, "GIAY_UY_QUYEN", row["id"], "luc_thu_hoi", None, actor.stamp,
                            data.get("can_cu") or row["can_cu"])
        return {"id": data["id"]}

    def replace_authorization(self, actor, data):
        row = self.children.authorization(data["id"])
        guardian = self.children.guardian(data["giamHo"])
        rule(guardian["tre"] == self.children.guardian(row["giamHo"])["tre"], "Giấy mới phải thuộc cùng trẻ.")
        start = data["tu_ngay"]
        rule(start >= actor.day, "Giấy mới không được hồi tố.")
        if start < row["den_ngay"] and not row["luc_thu_hoi"]:
            rule(start == actor.day, "Giấy thay thế chồng hạn phải bắt đầu hôm nay.")
            self.revoke_authorization(actor, {"id": row["id"], "can_cu": data["can_cu"]})
        result = self.authorize(actor, {key: value for key, value in data.items() if key != "id"},
                                activation=actor.stamp if start == actor.day else None)
        self._record_change(actor, guardian["tre"], "GIAY_UY_QUYEN", row["id"], "giay_ke_tiep", None,
                            result["id"], data["can_cu"])
        return result

    def add_care_note(self, actor, data):
        if actor.is_teacher:
            require_active_child(actor, self.enrollment, data["tre"], data["tu_ngay"])
        note = CareNote(data["tu_ngay"], data.get("den_ngay"))
        return {"id": self.children.add_care_note(**dict(data, den_ngay=note.end), trang_thai=CareNote.PENDING,
                                                  nguoi_lap=actor.id)}

    def confirm_care_note(self, actor, data):
        row = self.children.care_note(data["id"])
        CareNote.ensure_reviewer(row, actor.id)
        if row["trang_thai"] != CareNote.PENDING or dict(row).get("ly_do_tu_choi"):
            raise StaleState("Trạng thái đã đổi. Tải lại danh sách.")
        self.children.set_care_status(data["id"], CareNote.CONFIRMED)
        self._record_change(actor, row["tre"], "LUU_Y", row["id"], "trang_thai", CareNote.PENDING,
                            CareNote.CONFIRMED, row["can_cu"])
        return {"id": data["id"]}

    def reject_care_note(self, actor, data):
        row = self.children.care_note(data["id"])
        CareNote.ensure_reviewer(row, actor.id)
        rule(row["trang_thai"] == CareNote.PENDING and not row["ly_do_tu_choi"], "Lưu ý đã có quyết định.")
        self.children.update_record("LUU_Y", row["id"], {"ly_do_tu_choi": data["ly_do"]})
        self._record_change(actor, row["tre"], "LUU_Y", row["id"], "trang_thai", row["trang_thai"],
                            REJECTED, data["ly_do"])
        return {"id": row["id"]}

    def end_care_note(self, actor, data):
        row = self.children.care_note(data["id"])
        end = next_day(data["den_ngay"])
        rule(row["trang_thai"] == CareNote.CONFIRMED and data["den_ngay"] >= max(row["tu_ngay"], actor.day)
             and (not row["den_ngay"] or end < row["den_ngay"]), "Chọn ngày kết thúc sớm hợp lệ.")
        return self._update(actor, "LUU_Y", row, (row["tre"],), {"den_ngay": end}, data["ly_do"])

    def add_guardian(self, actor, data):
        values = dict(data)
        child, is_main, start = (values.pop(key) for key in ("tre", "chinh", "tu_ngay"))
        GuardianLink(is_main, is_main == 1 and self.children.has_current_main_guardian(child, start))
        person = self.children.add_contact(**values)
        return {"id": self.children.add_guardian(child, person, is_main, start, data["quan_he"])}

    def add_recipient(self, actor, data):
        return {"id": self.children.add_contact(**data)}

    def request_birthdate(self, actor, data):
        row = self.children.child(data["tre"])
        self._ensure_born(actor, data["ngay_sinh"])
        change = BirthdateChange(row["ngay_sinh"], data["ngay_sinh"])
        return {"id": self.children.add_history(
            tre=row["id"], doi_tuong="TRE", khoa_ban_ghi=row["id"], truong="ngay_sinh", gia_tri_truoc=change.current,
            gia_tri_de_nghi=change.proposed, can_cu=data["can_cu"], nguoi_de_nghi=actor.id, luc_de_nghi=actor.stamp,
            ket_qua=PENDING)}

    def decide_birthdate(self, actor, data):
        return self.birthdates.decide(actor, data["id"], data["quyet_dinh"], data.get("ly_do"))


CONTACT_FIELDS = (("ho_ten", "Họ tên"), ("quan_he", "Quan hệ"), ("sdt", "Điện thoại"),
                  ("dinh_danh", "Giấy định danh"))
PAPER_FIELDS = (("loai", "Loại giấy tờ"), ("moc_nop", "Mốc nộp", "date"),
                ("doi_chieu", "Đối chiếu", ("Thiếu", "Đã đối chiếu")),
                ("hen_bo_sung?", "Hẹn bổ sung", "date"), ("ngay_nhan?", "Ngày nhận", "date"))
AUTH_FIELDS = (("giamHo", "ID giám hộ", "number"), ("nguoiNhan", "ID người nhận", "number"),
               ("so_giay", "Số giấy ủy quyền"), START, ("den_ngay", "Đến hết ngày", "date"), ("can_cu", "Căn cứ"))
BASIS = ("can_cu", "Căn cứ")
OTHER_CHILD = ("khac_tre?", "Căn cứ là trẻ khác (khi trùng họ tên và ngày sinh)")
# Biểu mẫu hồ sơ tiếp nhận: ba phần Thông tin trẻ, Giám hộ và liên hệ, Giấy tờ. Mọi trường đều tùy chọn ở
# tầng lệnh; dịch vụ tự đòi đủ mục khi tạo hồ sơ và kiểm tra mục còn thiếu khi trình duyệt.
INTAKE_FIELDS = (
    ("dot?", "ID hồ sơ nháp", "number"), ("tre?", "ID trẻ đã có (tái nhập)", "number"),
    ("ma_tre?", "Mã trẻ"), ("ho_ten?", "Họ tên trẻ"), ("ngay_sinh?", "Ngày sinh", "date"),
    ("dinh_danh?", "Định danh trẻ"), OTHER_CHILD, ("ma?", "Mã đợt"), ("kenh?", "Kênh", ("Trực tiếp", "Trực tuyến")),
    ("ngay_du_kien?", "Ngày học dự kiến", "date"), ("ho_ten_giam_ho?", "Họ tên giám hộ"),
    ("quan_he?", "Quan hệ với trẻ"), ("sdt?", "Điện thoại"), ("dinh_danh_giam_ho?", "Định danh giám hộ"),
    RowsField("giay_to?", "Giấy tờ", (("id?", "ID giấy tờ", "number"), *PAPER_FIELDS)),
)

ACTIONS = [
    action("04", "child_edit", "Sửa hồ sơ trẻ", "vp", "children.edit_child", id_field("ID trẻ"),
           ("ho_ten", "Họ tên"), ("dinh_danh?", "Định danh mới"), BASIS, OTHER_CHILD),
    action("04", "contact_edit", "Sửa người liên hệ", "vp", "children.edit_contact", id_field("ID người liên hệ"),
           *CONTACT_FIELDS[:-1], ("dinh_danh?", "Giấy định danh mới"), BASIS),
    action("04", "guardian_edit", "Sửa quan hệ giám hộ", "vp", "children.edit_guardian",
           id_field("ID giám hộ"), ("quan_he", "Quan hệ với trẻ"), BASIS),
    action("04", "guardian_main_request", "Đề nghị đổi giám hộ chính", "vp", "children.request_main_guardian",
           id_field("ID giám hộ mới"), BASIS),
    action("04", "guardian_main_decide", "Quyết định đổi giám hộ chính", "bgh", "children.decide_main_guardian",
           id_field("ID đề nghị"), DECISION, ("ly_do?", "Lý do từ chối")),
    action("04", "paper_edit", "Sửa giấy tờ", "vp", "children.edit_paper", id_field("ID giấy tờ"), *PAPER_FIELDS, BASIS),
    action("04", "authorization_replace", "Gia hạn hoặc thay thế ủy quyền", "vp", "children.replace_authorization",
           id_field("ID giấy cũ"), *AUTH_FIELDS),
    action("04", "care_reject", "Từ chối lưu ý chăm sóc", "deputy", "children.reject_care_note",
           id_field("ID lưu ý"), ("ly_do", "Lý do từ chối")),
    action("04", "care_end", "Kết thúc sớm lưu ý chăm sóc", "vp", "children.end_care_note", id_field("ID lưu ý"),
           ("den_ngay", "Đến hết ngày", "date"), ("ly_do", "Lý do")),
    action("04", "intake", "Lưu nháp hồ sơ tiếp nhận", "vp", "children.save_intake", *INTAKE_FIELDS),
    action("04", "intake_submit", "Trình duyệt hồ sơ tiếp nhận", "vp", "children.submit_intake", *INTAKE_FIELDS),
    action("04", "intake_decide", "Quyết định tiếp nhận", "bgh", "children.decide_intake", id_field("ID đợt tiếp nhận"),
           DECISION, ("ly_do?", "Lý do từ chối")),
    action("04", "paper", "Bổ sung giấy tờ", "vp", "children.add_paper", ("dot", "ID đợt tiếp nhận", "number"),
           *PAPER_FIELDS),
    action("04", "authorization", "Ghi ủy quyền cố định", "vp", "children.authorize", *AUTH_FIELDS),
    action("04", "authorization_revoke", "Thu hồi ủy quyền", "vp", "children.revoke_authorization",
           id_field("ID giấy ủy quyền"), ("can_cu?", "Căn cứ thu hồi")),
    action("04", "care", "Ghi lưu ý chăm sóc", "vp " + GV, "children.add_care_note", CHILD, ("noi_dung", "Nội dung"),
           ("can_cu", "Căn cứ"), START, END),
    action("04", "care_confirm", "Xác nhận lưu ý chăm sóc", "deputy", "children.confirm_care_note", id_field("ID lưu ý")),
    action("04", "guardian", "Thêm giám hộ", "vp", "children.add_guardian", CHILD, *CONTACT_FIELDS,
           ("chinh", "Giám hộ chính", "count"), START),
    action("04", "recipient", "Thêm người được ủy quyền", "vp", "children.add_recipient", *CONTACT_FIELDS),
    action("04", "birthdate_request", "Đề nghị sửa ngày sinh", "vp", "children.request_birthdate", CHILD,
           ("ngay_sinh", "Ngày sinh đối chiếu", "date"), ("can_cu", "Căn cứ")),
    action("04", "birthdate_decide", "Quyết định sửa ngày sinh", "bgh", "children.decide_birthdate",
           id_field("ID đề nghị sửa ngày sinh"), DECISION, ("ly_do?", "Lý do từ chối")),
]
