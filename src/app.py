"""Gốc ghép nối (composition root): nơi duy nhất biết cả lớp của TV1 lẫn TV2.

Mỗi yêu cầu mở một giao dịch và một AppScope: mọi repository, dịch vụ, bus sự
kiện được tạo mới và tiêm qua hàm khởi tạo (Constructor Injection).
"""
import logging
from datetime import datetime, timedelta, timezone

from .bulk import BatchRollback, BulkImport, batch_types
from .infrastructure.database import Database
from .infrastructure.demo_accounts import provision_demo_accounts, write_login_file
from .infrastructure.exporters import ExporterFactory
from .infrastructure.schema import prepare_database, check_live
from .presentation import export_view, inbox
from .presentation.screen_view import ScreenView
from .shared.commands import DRAFT, PENDING, REJECTED, ActionCatalog
from .shared.errors import AppError, AuthenticationError, NotFound, PermissionDenied, valid
from .shared.events import EventBus
from .shared.security import (CLASS_SCOPED_SCREENS, ENTRY_POINTS, GRANTED_ROLES, MENU_GROUPS,
                              SCREENS, ActorFactory, screen_roles)
from .tv1.data.accounts import AccountRepository, AccountScreen
from .tv1.data.attendance import AttendanceRepository, AttendanceScreen
from .tv1.data.catalog import CatalogRepository, CatalogScreen, OperatingScreen
from .tv1.data.children import ChildRepository, ChildScreen
from .tv1.data.meals import MealRepository, MealScreen
from .tv1.data.menus import MenuRepository, MenuScreen
from .tv1.data.metrics import AttendanceMetric, ClassSizeMetric, MealMetric
from .tv1.data.placement import PlacementRepository, PlacementScreen
from .tv1.domain.accounts import PasswordHasher
from .tv1.data.opening import OpeningRepository
from .tv1.services import accounts, attendance, catalog, children, meals, opening, placement
from .tv2.data.billing import BillingRepository, BillingScreen
from .tv2.data.handoff import HandoffRepository, HandoffScreen
from .tv2.data.payments import PaymentRepository, PaymentScreen
from .tv2.data.reports import REPORT_COLUMNS, DebtMetric, ReportRepository, ReportScreen, RevenueMetric
from .tv2.data.scheduling import ScheduleRepository, ScheduleScreen
from .tv2.data.staff import StaffRepository, StaffScreen
from .tv2.services import billing, handoff, payments, reports, scheduling, staff

ACTION_MODULES = (accounts, catalog, children, placement, opening, attendance, meals,
                  staff, scheduling, handoff, billing, payments, reports)
LOG = logging.getLogger("kms.app")


class AppScope:
    """Bộ chứa phụ thuộc cho một giao dịch."""

    def __init__(self, app, sql):
        rules = app.settings.rules
        self.sql = sql
        self.events = EventBus()
        # ---- kho dữ liệu ----
        account_repo, catalog_repo = AccountRepository(sql), CatalogRepository(sql)
        child_repo, placement_repo = ChildRepository(sql), PlacementRepository(sql)
        attendance_repo, menu_repo, meal_repo = AttendanceRepository(sql), MenuRepository(sql), MealRepository(sql)
        staff_repo, schedule_repo, handoff_repo = StaffRepository(sql), ScheduleRepository(sql), HandoffRepository(sql)
        billing_repo, payment_repo, report_repo = BillingRepository(sql), PaymentRepository(sql), ReportRepository(sql)
        self.catalog_repo = catalog_repo
        # ---- hợp đồng TV1 <-> TV2 ----
        enrollment = placement.EnrollmentDirectory(placement_repo, catalog_repo)
        self.actors = ActorFactory(account_repo, account_repo, schedule_repo, staff_repo)
        # ---- dịch vụ TV1 ----
        self.accounts = accounts.AccountService(account_repo, app.hasher, staff_repo)
        self.auth = accounts.AuthService(account_repo, app.hasher, app.sessions, staff_repo,
                                         app.business_clock()[0], app.codes, app.settings.demo.show_demo_otp)
        self.catalog = catalog.CatalogService(catalog_repo, rules.class_size_cap, enrollment, billing_repo,
                                              schedule_repo)
        self.operating = catalog.OperatingService(catalog_repo, billing_repo)
        self.children = children.ChildService(child_repo, enrollment, handoff_repo)
        self.attendance = attendance.AttendanceService(attendance_repo, placement_repo, handoff_repo, self.events)
        self.placement = placement.PlacementService(placement_repo, child_repo, self.attendance, self.events,
                                                    rules.class_size_cap)
        self.menus = meals.MenuService(menu_repo, child_repo, enrollment)
        self.meals = meals.MealService(meal_repo, menu_repo, self.attendance, enrollment, handoff_repo, self.events)
        # ---- dịch vụ TV2 ----
        self.staff = staff.StaffService(staff_repo, rules.short_leave_max_working_days)
        self.schedule = scheduling.ScheduleService(schedule_repo, rules.short_leave_max_working_days, staff_repo,
                                                   enrollment)
        self.handoff = handoff.HandoffService(handoff_repo, enrollment, child_repo, self.attendance,
                                              rules.group_arrival_max)
        self.billing = billing.BillingService(billing_repo, enrollment, self.attendance, catalog_repo, payment_repo,
                                              self.events)
        self.payments = payments.PaymentService(payment_repo, enrollment, self.events)
        # ---- mở lớp năm học: TV1 dùng HomeroomQuery/HomeroomPlanner của TV2, TV2 báo lại qua ClassOpeningRecorder ----
        self.openings = opening.OpeningService(OpeningRepository(sql), placement_repo, catalog_repo, self.catalog,
                                               self.placement, schedule_repo, self.schedule, self.events,
                                               rules.class_size_cap)
        self.schedule.bind_openings(self.openings)
        metrics = {metric.code: metric for metric in (ClassSizeMetric(sql), AttendanceMetric(sql),
                                                      RevenueMetric(sql), DebtMetric(sql), MealMetric(sql))}
        freshness = reports.ReportFreshness(report_repo, metrics)
        freshness.subscribe(self.events)
        self.reports = reports.ReportService(report_repo, metrics, enrollment, catalog_repo, freshness, schedule_repo)
        # ---- mô hình đọc từng màn hình ----
        self.screens = {
            "01": AccountScreen(staff_repo), "02": CatalogScreen(), "03": OperatingScreen(), "04": ChildScreen(),
            "05": PlacementScreen(staff_repo), "06": StaffScreen(), "07": ScheduleScreen(), "08": HandoffScreen(),
            "09": AttendanceScreen(enrollment.calendar), "10": MenuScreen(), "11": MealScreen(), "12": BillingScreen(),
            "13": PaymentScreen(), "14": ReportScreen(report_repo, freshness.diff, self.reports.lines.current),
        }


class Application:
    """Điểm vào của mọi ca sử dụng; tầng HTTP và test chỉ gọi lớp này."""

    def __init__(self, settings):
        self.settings = settings
        self.database = Database(settings.database.path, settings.database.busy_timeout_seconds)
        self.hasher = PasswordHasher(settings.security.password_min_length, settings.security.scrypt_n)
        self.sessions = accounts.SessionStore(settings.security.session_minutes)
        security = settings.security
        self.codes = accounts.OneTimeCodes(security.otp_minutes, security.otp_max_attempts, security.otp_digits)
        self.actions = ActionCatalog(settings.rules.text_max_length)
        self.bulk = BulkImport()
        for module in ACTION_MODULES:
            self.actions.register(*module.ACTIONS)

    def business_clock(self):
        if self.settings.production:
            now = datetime.now(timezone(timedelta(hours=7)))
            return now.date().isoformat(), now.strftime("%H:%M")
        return self.settings.demo.business_day, self.settings.demo.business_time

    def prepare(self):
        """Dựng hoặc nâng cấp CSDL, rồi bổ sung Email/SĐT và mật khẩu ban đầu cho tài khoản demo."""
        if self.settings.production:
            return check_live(self.settings.database)
        status = prepare_database(self.settings.database)
        provision_demo_accounts(self.settings.database.path, self.hasher, self.settings.demo.initial_password)
        return status

    def write_demo_logins(self, target=None):
        """Sinh tệp đăng nhập demo cục bộ (đường dẫn trong .gitignore); không đổi mật khẩu đã đổi."""
        if self.settings.production:
            raise PermissionDenied("Đã tắt xuất tài khoản demo.")
        demo = self.settings.demo
        rows = provision_demo_accounts(self.settings.database.path, self.hasher, demo.initial_password)
        return write_login_file(target or demo.login_file, rows, self.hasher, demo.initial_password)

    # ---- ngữ cảnh người dùng ----
    def _actor(self, scope, role, context, token):
        valid(isinstance(context, dict), "Dữ liệu yêu cầu không hợp lệ.")
        session_account = None
        if token:
            session_account = self.sessions.account_for(token)
        elif not self.settings.demo.allow_role_header:
            raise AuthenticationError("Cần đăng nhập.")
        day, hour = self.business_clock()
        if not self.settings.production:
            day, hour = context.get("date", day), context.get("time", hour)
        return scope.actors.build(role, day, hour, session_account)

    # ---- ca sử dụng ----
    def run_action(self, screen, name, role, context, data, token=None):
        valid(isinstance(data, dict), "Dữ liệu yêu cầu không hợp lệ.")
        spec = self.actions.find(screen, name)
        with self.database.transaction() as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            # Quyền thực hiện lệnh theo Phụ lục A độc lập với quyền mở màn hình.
            actor.require_active_role()
            actor.require_role(spec.roles)
            handler = getattr(getattr(scope, spec.service), spec.method)
            result = handler(actor, spec.clean(data))
        if screen == "01" and name in {"password", "account_state"}:
            self.sessions.invalidate(result["id"])
            self.codes.discard(result["id"])
        return result

    def screen_data(self, screen, role, context, token=None):
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            return self._render(scope, self._actor(scope, role, context, token), screen, context)

    def _render(self, scope, actor, screen, context):
        """Dựng một màn hình trong giao dịch đọc đang mở."""
        actor.allow_screen(screen)
        group = context.get("group", "")
        valid(not group or (isinstance(group, str) and group.isascii() and group.isdecimal()), "ID lớp không hợp lệ.")
        group = int(group) if group else None
        if group and (actor.is_teacher or actor.role in GRANTED_ROLES) and screen in CLASS_SCOPED_SCREENS:
            actor.require_group(group, actor.day, actor.hour)
        view = ScreenView(actor, scope.sql, group)
        if screen == "04":
            status = context.get("status", "")
            valid(status in ("", "Đang học", "Thôi học", "Nghỉ học", "Nghỉ dài ngày", "Bảo lưu",
                             "Chưa xếp lớp", DRAFT, PENDING, REJECTED), "Trạng thái hồ sơ không hợp lệ.")
            view.params.update(child_status=status, child_group=group)
        scope.screens[screen].render(view)
        classes = scope.catalog_repo.class_choices(actor.day)
        if screen in CLASS_SCOPED_SCREENS:
            classes = [c for c in classes if view.allows(c["id"])]
        actions = self.actions.visible(screen, actor.role)
        keys = {spec["key"] for spec in actions}
        notices = [notice if notice.get("action", {}).get("key", "") in keys | {""} else
                   {key: value for key, value in notice.items() if key != "action"} for notice in view.notices]
        return {"screen": screen, "title": SCREENS[screen][0], "actor": actor.role, "panels": view.panels,
                "actions": actions, "groups": classes, "links": view.links, "notices": notices,
                "imports": batch_types(screen, actor.role),
                "export_panels": [panel["key"] for panel in view.panels
                                  if export_view.can_export(screen, actor.role, panel["key"])]}

    def capture_handover(self, day=None, hour=None):
        """Ghi bản bàn giao sáng cho mọi lớp đã tới mốc (luồng nền của máy chủ gọi định kỳ).

        Mỗi lớp một giao dịch riêng: lỗi cấu hình của một lớp không chặn lớp khác.
        """
        today, current = self.business_clock()
        day = day or today
        now = day + " " + (hour or current)
        with self.database.transaction(write=False) as sql:
            groups = [row["id"] for row in AppScope(self, sql).catalog_repo.classes()]
        created = []
        for group in groups:
            try:
                with self.database.transaction() as sql:
                    result = AppScope(self, sql).attendance.capture_handover(group, day, now)
            except AppError as error:
                LOG.warning("Lớp %s ngày %s chưa ghi được bản bàn giao: %s", group, day, error)
                continue
            if result:
                created.append(result)
        return created

    def import_template(self, screen, kind, role, context, extension, token=None):
        with self.database.transaction(write=False) as sql:
            actor = self._actor(AppScope(self, sql), role, context, token)
            actor.allow_screen(screen)
            return self.bulk.template(screen, kind, actor, extension)

    def import_batch(self, screen, kind, role, context, payload, commit=False, token=None):
        try:
            with self.database.transaction() as sql:
                scope = AppScope(self, sql)
                actor = self._actor(scope, role, context, token)
                actor.allow_screen(screen)
                return self.bulk.run(scope, actor, screen, kind, payload, commit)
        except BatchRollback as rollback:
            return rollback.preview

    def reveal_pickup(self, role, context, request_id, token=None):
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.allow_screen("08")
            return scope.handoff.reveal_identity(actor, request_id)

    def report_file(self, role, context, file_id, token=None):
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.allow_screen("14")
            return scope.reports.file(actor, file_id)

    def export(self, screen, role, context, panel_key, extension, token=None):
        """Xuất một bảng của màn hình theo đúng phạm vi người xem đang thấy."""
        exporter = ExporterFactory.create(extension)
        data = self.screen_data(screen, role, context, token)
        source = {"fees": "catalog"} if screen == "02" else {}
        if screen == "08":
            source = {"checkin": "roster", "checkout": "roster"}
        panel = next((p for p in data["panels"] if p["key"] == source.get(panel_key, panel_key)), None)
        if panel is None:
            raise NotFound("Không có bảng cần xuất trên màn hình này.")
        rows = export_view.filtered_rows(screen, panel_key, panel, data, context,
                                         self.settings.demo.business_day, self.settings.demo.business_time)
        report_version = context.get("report_version")
        if screen == "14":
            report_filters = {"report_period": "ky", "report_department": "bo_phan",
                              "report_form": "hinh_thuc", "report_status": "trang_thai"}
            rows = [row for row in rows if all(
                not context.get(param) or row.get(field) == context.get(param)
                for param, field in report_filters.items()
            )]
        if report_version:
            valid(screen == "14" and panel_key in {"school", "inbox", "mine"} and
                  report_version.isascii() and report_version.isdecimal(), "Phiên báo cáo không hợp lệ.")
            rows = [row for row in rows if str(row["id"]) == report_version]
            if not rows:
                raise NotFound("Không tìm thấy phiên báo cáo trong phạm vi đang xem.")
        facet = context.get("facet")
        if facet:
            valid(facet in {"lop", "loai", "loai_nhan_su", "chuc_danh", "trang_thai", "quyet_dinh",
                            "ca", "vai_tro", "vai_tro_co_ban", "ky", "phuong_thuc", "doi_chieu", "bua", "bo_phan"}
                  and screen in {"01", "02", "05", "06", "07", "11", "13"},
                  "Bộ lọc không hợp lệ.")
            rows = [row for row in rows if str(row.get(facet, "")) == context.get("value")]
        receipt = context.get("receipt")
        if receipt:
            valid(screen == "13" and panel_key == "receipts" and receipt.isascii() and receipt.isdecimal(),
                  "Biên lai không hợp lệ.")
            rows = [row for row in rows if str(row["id"]) == receipt]
            if not rows:
                raise NotFound("Không tìm thấy biên lai.")
        keys = list(dict.fromkeys(key for row in (*panel["rows"], *rows) for key in row if not key.startswith("_")))
        if not keys:
            keys = panel.get("columns") or []
        columns = (REPORT_COLUMNS if screen == "14" and panel_key in {"school", "inbox", "mine"} else
                   [(key, key.replace("_", " ")) for key in keys])
        title = {"fees": "Biểu phí", "checkin": "Đón theo danh sách lớp",
                 "checkout": "Trả theo danh sách lớp"}.get(panel_key, panel["title"])
        content = exporter.export(title, columns, rows)
        suffix = f"-{receipt or report_version}" if receipt or report_version else ""
        return f"MH-{screen}-{panel_key}{suffix}.{exporter.extension}", exporter.content_type, content

    def login(self, username, password):
        with self.database.transaction(write=False) as sql:
            return AppScope(self, sql).auth.login(username, password)

    def logout(self, token):
        self.sessions.close(token)

    def change_password(self, token, current, new):
        """Đổi mật khẩu của chính tài khoản đang đăng nhập (cần phiên, không dùng vai trò mẫu)."""
        if not token:
            raise AuthenticationError("Cần đăng nhập để đổi mật khẩu.")
        account_id = self.sessions.account_for(token)
        with self.database.transaction() as sql:
            return AppScope(self, sql).auth.change_password(account_id, current, new)

    def request_password_reset(self, identifier):
        if self.settings.production:
            raise PermissionDenied("Liên hệ Hiệu trưởng để đặt lại mật khẩu.")
        with self.database.transaction(write=False) as sql:
            return AppScope(self, sql).auth.request_reset(identifier)

    def reset_password(self, identifier, code, new):
        if self.settings.production:
            raise PermissionDenied("Liên hệ Hiệu trưởng để đặt lại mật khẩu.")
        with self.database.transaction() as sql:
            return AppScope(self, sql).auth.reset_password(identifier, code, new)

    def inbox(self, role, context, token=None):
        """Việc chờ duyệt theo vai đang dùng: số bản ghi ở từng hàng đợi và màn hình mở ra."""
        valid(isinstance(context, dict), "Dữ liệu yêu cầu không hợp lệ.")
        # Mọi hàng đợi đọc trong một giao dịch: số đếm cùng một thời điểm và người dùng chỉ được xác định một lần.
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.require_active_role()
            items = inbox.collect(
                lambda screen: self._render(scope, actor, screen, context),
                lambda screen: actor.role in screen_roles(screen),
                lambda screen, key: actor.role in self.actions.find(screen, key).roles)
        return {"actor": actor.role, "items": items, "total": sum(item["count"] for item in items)}

    def export_inbox(self, role, context, extension, token=None):
        rows = self.inbox(role, context, token)["items"]
        exporter = ExporterFactory.create(extension)
        columns = [("screen", "Màn hình"), ("label", "Hàng đợi"), ("count", "Số hồ sơ")]
        rows = [{**row, "screen": f"MH-{row['screen']}"} for row in rows]
        return (f"hang-doi.{exporter.extension}", exporter.content_type,
                exporter.export("Hàng đợi", columns, rows))

    def demo(self, token=None, context=None):
        roles = {}
        username = None
        today, current = self.business_clock()
        if token or self.settings.demo.allow_role_header:
            context = {} if self.settings.production else (context or {})
            day = context.get("date", today)
            hour = context.get("time", current)
            with self.database.transaction(write=False) as sql:
                actors = AppScope(self, sql).actors
                if token:
                    account_id = self.sessions.account_for(token)
                    roles = actors.session_roles(account_id, day, hour)
                    username = AccountRepository(sql).account(account_id)["ten_dang_nhap"]
                else:
                    roles = actors.demo_roles(day, hour)
        if self.settings.production and "gv" in roles:
            roles["gv"] = "Giáo viên"
        return {"roles": roles, "username": username, "allowRoleHeader": self.settings.demo.allow_role_header,
                "businessDate": today, "businessTime": current, "production": self.settings.production,
                "entries": {role: screen for role, (_, screen) in ENTRY_POINTS.items()},
                "menuGroups": MENU_GROUPS, "groupArrivalMax": self.settings.rules.group_arrival_max,
                "screens": {key: {"title": title, "menu": title, "menuLabel": title, "roles": screen_roles(key)}
                            for key, (title, _) in SCREENS.items()}}

    def health(self):
        with self.database.transaction(write=False) as sql:
            foreign_keys = sql.scalar("PRAGMA foreign_keys")
            sql.scalar("SELECT 1 FROM TRE")
        return {"ok": True, "foreign_keys": bool(foreign_keys)}
