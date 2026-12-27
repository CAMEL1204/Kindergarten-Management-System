"""Mỗi màn hình một lớp. `start(key, body)` đi đúng đường người dùng tới biểu mẫu của thao tác `key`.

Bốn kiểu đường đi:
- ("primary", bảng)              nút chính ở đầu bảng;
- ("row", bảng, trường)          nút ngay trên dòng của bản ghi có ID = body[trường];
- ("detail", bảng, trường)       mở chi tiết bản ghi rồi bấm nút thao tác;
- ("queue", loại việc)           tab Chờ quyết định của ban giám hiệu, nút Xem và quyết định.
"""
import re

from playwright.sync_api import expect

from .screen import ScreenPage


class RoutedScreen(ScreenPage):
    routes = {}

    def route(self, key, body):
        return self.routes[key]

    def start(self, key, body):
        """Mở biểu mẫu của thao tác. Trả về ngăn kéo sẵn sàng để điền."""
        kind, panel, *field = self.route(key, body)
        if kind == "primary":
            return self.start_primary(panel, **self.extra(panel))
        if kind == "queue":
            return self.open_queue(panel).start(key)
        record = body[field[0]]
        if kind == "row":
            return self.inline(panel, record, key, **self.extra(panel))
        return self.open_record(panel, record, **self.extra(panel)).start(key)

    def extra(self, panel):
        return {}

    def perform(self, key, body, skip=()):
        """Làm trọn một thao tác qua giao diện. Trả về phản hồi HTTP của máy chủ."""
        drawer = self.start(key, body)
        drawer.fill({name: value for name, value in body.items() if name not in skip})
        return drawer.submit()


class AccountsPage(RoutedScreen):
    number = "01"
    routes = {
        "account": ("primary", "accounts"), "password": ("row", "accounts", "id"),
        "account_state": ("row", "accounts", "id"), "subsystem_grant": ("detail", "accounts", "taiKhoan"),
        "subsystem_revoke": ("detail", "subsystems", "id"), "grant": ("detail", "accounts", "taiKhoan"),
        "revoke": ("row", "grants", "id"),
    }


class CatalogPage(RoutedScreen):
    number = "02"
    routes = {
        "catalog": ("primary", "catalog"), "catalog_submit": ("row", "catalog", "id"),
        "catalog_approve": ("row", "catalog", "id"), "catalog_cancel": ("row", "catalog", "id"),
        "catalog_end": ("detail", "catalog", "id"), "class": ("primary", "classes"),
        "class_approve": ("detail", "classes", "id"), "class_end": ("detail", "classes", "id"),
        "class_cancel": ("detail", "classes", "id"), "waiver": ("primary", "waivers"),
        "waiver_decide": ("detail", "waivers", "id"), "waiver_revoke": ("detail", "waivers", "id"),
    }

    def route(self, key, body):
        if key.startswith("catalog_"):
            kind = self.api.value("SELECT loai FROM DANH_MUC WHERE id=?", body["id"])
            return (self.routes[key][0], "fees" if kind == "Biểu phí" else "catalog", "id")
        return self.routes[key]

    def start(self, key, body):
        if key == "class_revise":
            term = self.api.value("SELECT max(id) FROM HIEU_LUC_LOP WHERE lop=?", body["lop"])
            return self.open_record("classes", term).start(key)
        if key.startswith("catalog_") and self.route(key, body)[1] == "fees":
            # `?tab=fees` mở nhầm tab (kiểm riêng ở test_40_ui.py), nên bấm tab như người dùng rồi tìm đúng dòng.
            self.open()
            self.tab("fees")
            row = self.row(self.api.get("DANH_MUC", body["id"])["ma"])
            if self.routes[key][0] == "row":
                row = row.filter(has=self.page.locator(f'[data-office-action="{key}"]'))
                expect(row).to_have_count(1)
                row.locator(f'[data-office-action="{key}"]').click()
                return self.drawer.expect_open()
            expect(row).to_have_count(1)
            row.get_by_role("button", name="Mở chi tiết").click()
            return self.drawer.expect_open().start(key)
        return super().start(key, body)


class ConfigPage(RoutedScreen):
    number = "03"
    routes = {"config": ("primary", "config")}


class ChildrenPage(RoutedScreen):
    number = "04"
    routes = {
        "child_edit": ("detail", "children", "id"), "contact_edit": ("detail", "contacts", "id"),
        "guardian_edit": ("detail", "guardians", "id"), "guardian_main_request": ("detail", "guardians", "id"),
        "guardian_main_decide": ("queue", "Đổi giám hộ chính"), "paper_edit": ("detail", "papers", "id"),
        "authorization_replace": ("detail", "authorizations", "id"), "care_reject": ("detail", "care", "id"),
        "care_end": ("detail", "care", "id"), "intake_decide": ("detail", "intakes", "id"),
        "paper": ("detail", "intakes", "dot"), "authorization": ("detail", "guardians", "giamHo"),
        "authorization_revoke": ("detail", "authorizations", "id"), "care": ("detail", "children", "tre"),
        "care_confirm": ("detail", "care", "id"), "guardian": ("detail", "children", "tre"),
        "recipient": ("primary", "contacts"), "birthdate_request": ("detail", "children", "tre"),
        "birthdate_decide": ("queue", "Sửa ngày sinh"),
    }

    def route(self, key, body):
        # Giáo viên không có nút trên hồ sơ trẻ, ghi lưu ý từ bảng Lưu ý chăm sóc.
        if key == "care" and self.role.startswith("gv"):
            return ("primary", "care")
        return self.routes[key]

    def start_intake(self):
        return self.start_primary("intakes")

    def reopen_intake(self, key):
        drawer = self.open_record("intakes", key)
        self.page.locator("#api-intake-open").click()
        expect(drawer.save).to_have_text("Lưu nháp")
        return drawer

    def fill_intake(self, body):
        """Điền hồ sơ tiếp nhận: trẻ, giám hộ, từng dòng giấy tờ."""
        for section in self.drawer.form.locator("details.intake-section").all():
            section.evaluate("el => { el.open = true; }")
        papers = body.get("giay_to", [])
        self.drawer.fill({key: value for key, value in body.items() if key not in ("giay_to", "khac_tre", "dot")})
        for index, paper in enumerate(papers):
            if index >= self.page.locator(".paper-row").count():
                self.page.locator("#api-paper-add").click()
            row = self.page.locator(".paper-row").nth(index)
            for name, value in paper.items():
                if name != "id":
                    self.drawer.fill_one(row.locator(f'[data-key="{name}"]'), value)
        if "khac_tre" in body:
            self.drawer.fill({"khac_tre": body["khac_tre"]})
        return self.drawer

    def perform(self, key, body, skip=()):
        if key not in ("intake", "intake_submit"):
            return super().perform(key, body, skip)
        self.start_intake()
        self.fill_intake(body)
        return self.drawer.submit(self.drawer.save if key == "intake" else self.drawer.save_alt)


class PlacementPage(RoutedScreen):
    number = "05"
    routes = {
        "placement": ("primary", "unassigned"), "placement_decide": ("detail", "moves", "id"),
        "opening": ("primary", "openings"), "opening_line": ("detail", "opening_lines", "id"),
        "opening_submit": ("detail", "openings", "id"), "opening_decide": ("detail", "openings", "id"),
    }

    def start_move(self, name):
        """Trình biến động từ dòng của trẻ trong danh sách lớp."""
        self.open(tab="roster").search(name)
        self.row(name).get_by_role("button", name="Mở chi tiết").click()
        return self.drawer.expect_open().start("placement")


class StaffPage(RoutedScreen):
    number = "06"
    routes = {
        "staff": ("primary", "staff"), "credential": ("detail", "staff", "nhanSu"),
        "staff_edit": ("detail", "staff", "id"), "credential_edit": ("detail", "credentials", "id"),
        "staff_paper": ("detail", "staff", "nhanSu"), "staff_paper_edit": ("detail", "staff_papers", "id"),
        "staff_change": ("row", "staff", "nhanSu"), "staff_confirm": ("detail", "changes", "id"),
    }


class SchedulePage(RoutedScreen):
    number = "07"
    routes = {
        "plan": ("primary", "plans"), "assignment": ("primary", "schedule"),
        "assignment_edit": ("detail", "schedule", "id"), "plan_submit": ("detail", "plans", "id"),
        "plan_decide": ("detail", "plans", "id"), "leave": ("primary", "schedule"),
        "leave_decide": ("detail", "leave", "id"), "substitute_decide": ("detail", "schedule", "id"),
    }

    def start(self, key, body):
        if key == "homeroom_change":
            line = self.api.value("""SELECT p.id FROM PHAN_CONG p JOIN PHUONG_AN_PHAN_CONG q ON q.id=p.phuongAn
                WHERE p.lop=? AND p.vai_tro='Chủ nhiệm' AND q.trang_thai='Đã duyệt' ORDER BY p.id""", body["lop"])
            return self.open_record("schedule", line).start(key)
        return super().start(key, body)


class HandoffPage(RoutedScreen):
    number = "08"
    routes = {
        "absence_cancel": ("detail", "absences", "id"), "late_pickup_note": ("detail", "late_pickup", "id"),
        "cancel_decide": ("detail", "departures", "id"), "pickup_verify": ("detail", "requests", "id"),
        "pickup_decide": ("detail", "requests", "id"),
    }

    def main_tab(self, title):
        self.page.locator("#api-main-tabs").get_by_role("button", name=title, exact=True).click()
        return self

    def child(self, key):
        """Dòng của một trẻ trên danh sách đón hoặc trả."""
        name = self.api.get("TRE", key)["ho_ten"]
        return self.table_rows.filter(has=self.page.locator("td.child b", has_text=name))

    def start_arrival(self, key):
        self.child(key).locator("[data-arrive]").click()
        return self.drawer.expect_open()

    def start_departure(self, key):
        self.child(key).locator("[data-depart]").click()
        return self.drawer.expect_open()

    def start_absence(self, key):
        self.child(key).locator("[data-absence]").click()
        return self.drawer.expect_open()

    def pick(self, *keys):
        for key in keys:
            self.page.locator(f'[data-pick="{key}"]').check()
        return self

    @property
    def group_save(self):
        return self.page.locator("#api-group-save")

    @property
    def group_dialog(self):
        return self.page.get_by_role("dialog", name=re.compile(r"^Ghi (đón|trả) \d+ trẻ$"))

    def open_group(self):
        """Bấm Ghi đón (hoặc Ghi trả) N trẻ để mở hộp xác nhận, chưa ghi gì."""
        self.group_save.click()
        expect(self.group_dialog).to_be_visible()
        return self.group_dialog

    def confirm_group(self):
        with self.page.expect_response(lambda reply: "/actions/group_arrival" in reply.url) as waiting:
            self.group_dialog.get_by_role("button", name="Xác nhận đón").click()
        return waiting.value

    def departure_row(self, key):
        """Dòng của một trẻ trong hộp xác nhận trả nhóm."""
        return self.group_dialog.locator(f'[data-child="{key}"]')

    def fill_departure(self, row):
        """Chọn người nhận và nhập giờ giao của một trẻ, theo thân yêu cầu của group_departure."""
        basis = next((name for name in ("giamHo", "uyQuyen", "yeuCau") if name in row), None)
        line = self.departure_row(row["tre"])
        line.locator('[name="gio"]').fill(row.get("gio", ""))
        if basis:
            line.locator('[name="nguoi"]').select_option(f"{basis}:{row[basis]}")
        return self

    def confirm_departure(self):
        with self.page.expect_response(lambda reply: "/actions/group_departure" in reply.url) as waiting:
            self.group_dialog.get_by_role("button", name="Xác nhận trả").click()
        return waiting.value

    def save_departure(self, rows):
        self.open(tab="checkout")
        self.pick(*(row["tre"] for row in rows))
        self.open_group()
        for row in rows:
            self.fill_departure(row)
        return self.confirm_departure()

    def save_group(self, note=""):
        self.open_group().locator('[name="ghi_chu"]').fill(note)
        return self.confirm_group()

    def start(self, key, body):
        if key == "cancel":
            kind = self.api.get("LUOT_GIAO_NHAN", body["id"])["loai"]
            return self.open_record("arrivals" if kind == "Đón" else "departures", body["id"]).start(key)
        if key == "absence":
            if self.role == "vp":
                return self.start_primary("absences")
            self.open(tab="checkin")
            return self.start_absence(body["tre"])
        if key == "pickup_request":
            child = self.api.value("""SELECT x.tre FROM LUOT_GIAO_NHAN g JOIN LICH_SU_XEP_LOP x ON x.id=g.xepLop
                                      WHERE g.id=?""", body["luotDon"])
            self.open(tab="checkout")
            self.child(child).locator("[data-pickup]").click()
            return self.drawer.expect_open()
        if key == "trip":
            self.open(tab="checkin" if body["loai"] == "Đón" else "checkout")
            return (self.start_arrival if body["loai"] == "Đón" else self.start_departure)(body["tre"])
        return super().start(key, body)

    def perform(self, key, body, skip=()):
        if key == "group_arrival":
            self.open(tab="checkin")
            self.pick(*body["ds_tre"].split(","))
            return self.save_group(body.get("ghi_chu", ""))
        if key == "group_departure":
            return self.save_departure(body["ds_tra"])
        if key == "trip" and body["loai"] == "Đón":
            return self.start(key, body).submit()
        if key == "trip":
            basis = next(name for name in ("giamHo", "uyQuyen", "yeuCau") if name in body)
            drawer = self.start(key, body)
            return drawer.fill({"nguoi": f"{basis}:{body[basis]}", "gio": body["gio"]}).submit()
        if key == "absence" and self.role != "vp":
            skip = (*skip, "tre")
        return super().perform(key, body, skip)


class AttendancePage(RoutedScreen):
    number = "09"
    routes = {
        "absence_conclude": ("row", "not_arrived", "tre"),
        "attendance_request": ("detail", "attendance", "id"), "attendance_decide": ("detail", "adjustments", "id"),
    }

    @property
    def lock_buttons(self):
        """Nút chốt của từng lớp, chỉ có khi đã tới mốc khóa."""
        return self.page.locator("[data-lock-class]")

    def start(self, key, body):
        if key != "lock":
            return super().start(key, body)
        self.open()
        self.page.locator(f'[data-lock-class="{body["lop"]}"]').click()
        return self.drawer.expect_open()

    def perform(self, key, body, skip=()):
        return super().perform(key, body, ("lop",) if key == "lock" else skip)


class MenuPage(RoutedScreen):
    number = "10"
    routes = {
        "menu": ("primary", "menu"), "meal": ("detail", "menu", "thucDon"), "dish_edit": ("detail", "meals", "id"),
        "menu_submit": ("detail", "menu", "id"), "menu_decide": ("detail", "menu", "id"),
        "announce": ("detail", "menu", "id"), "meal_feedback": ("primary", "feedback"),
    }

    def choose_week(self, day):
        """Mở lịch chọn tuần và gõ ngày dd/mm/yyyy."""
        self.page.locator("#api-week-range").click()
        self.page.locator("#api-week-date").fill(day)
        self.page.locator("#api-week-form").get_by_role("button", name="Xem tuần").click()
        return self

    @property
    def week(self):
        return self.page.locator("#api-week-range-text")


class MealPage(RoutedScreen):
    number = "11"
    routes = {
        "meal_adjust": ("row", "batches", "bangChot"), "meal_send": ("row", "batches", "bangChot"),
        "meal_receive": ("row", "batches", "bangChot"),
    }

    def start(self, key, body):
        if key == "meal_count":
            self.open(tab="batches")
            self.page.locator("#api-meal-count").click()
            return self.drawer.expect_open()
        if key == "meal_confirm":
            # Bảng điều chỉnh đánh dấu dòng theo bảng chốt chứa nó.
            batch = self.api.get("DIEU_CHINH_SUAT", body["id"])["bangChot"]
            self.open(tab="adjust", record=batch)
            row = self.selected.filter(has_text="Chờ xác nhận")
            expect(row).to_have_count(1)
            row.get_by_role("button", name="Mở chi tiết").click()
            return self.drawer.expect_open().start(key)
        return super().start(key, body)


class BillingPage(RoutedScreen):
    number = "12"
    routes = {
        "period_add": ("primary", "periods"), "period_edit": ("detail", "periods", "id"),
        "period_close": ("detail", "periods", "id"), "bill": ("primary", "bill"),
        "reconcile": ("row", "bill", "id"), "bill_submit": ("row", "bill", "id"),
        "bill_decide": ("detail", "bill", "id"), "bill_publish": ("row", "bill", "id"),
    }

    def extra(self, panel):
        return {"period": "*"} if panel == "bill" else {}


class PaymentPage(RoutedScreen):
    number = "13"
    routes = {
        "receipt": ("primary", "receipts"), "credit": ("primary", "credit"), "voucher": ("primary", "vouchers"),
        "debt_reminder": ("row", "overdue", "bang"),
        "voucher_decide": ("detail", "vouchers", "id"),
    }


class ReportPage(RoutedScreen):
    number = "14"
    routes = {
        "report": ("primary", "mine"), "report_edit": ("row", "mine", "id"), "report_send": ("detail", "mine", "id"),
        "report_decide": ("detail", "inbox", "id"),
    }


SCREEN_PAGES = {page.number: page for page in (
    AccountsPage, CatalogPage, ConfigPage, ChildrenPage, PlacementPage, StaffPage, SchedulePage, HandoffPage,
    AttendancePage, MenuPage, MealPage, BillingPage, PaymentPage, ReportPage)}
