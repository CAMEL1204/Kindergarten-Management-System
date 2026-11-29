"""Gốc ghép nối (composition root): nơi duy nhất biết cả lớp của TV1 lẫn TV2.

Mỗi yêu cầu mở một giao dịch và một AppScope: mọi repository, dịch vụ, bus sự
kiện được tạo mới và tiêm qua hàm khởi tạo (Constructor Injection).
"""
from .infrastructure.database import Database
from .infrastructure.exporters import ExporterFactory
from .infrastructure.schema import prepare_database
from .presentation.screen_view import ScreenView
from .shared.commands import ActionCatalog
from .shared.errors import AuthenticationError, NotFound, PermissionDenied, ValidationError, valid
from .shared.events import EventBus
from .shared.security import CLASS_SCOPED_SCREENS, GRANTED_ROLES, ROLES, SCREENS, ActorFactory, screen_roles
from .tv1.data.accounts import AccountRepository, AccountScreen
from .tv1.data.attendance import AttendanceRepository, AttendanceScreen
from .tv1.data.catalog import CatalogRepository, CatalogScreen, OperatingScreen
from .tv1.data.children import ChildRepository, ChildScreen
from .tv1.data.meals import MealRepository, MealScreen
from .tv1.data.menus import MenuRepository, MenuScreen
from .tv1.data.metrics import AttendanceMetric, ClassSizeMetric, MealMetric
from .tv1.data.placement import PlacementRepository, PlacementScreen
from .tv1.domain.accounts import PasswordHasher
from .tv1.services import accounts, attendance, catalog, children, meals, placement
from .tv2.data.billing import BillingRepository, BillingScreen
from .tv2.data.handoff import HandoffRepository, HandoffScreen
from .tv2.data.payments import PaymentRepository, PaymentScreen
from .tv2.data.reports import ReportRepository, ReportScreen, RevenueMetric
from .tv2.data.scheduling import ScheduleRepository, ScheduleScreen
from .tv2.data.staff import StaffRepository, StaffScreen
from .tv2.services import billing, handoff, payments, reports, scheduling, staff

ACTION_MODULES = (accounts, catalog, children, placement, attendance, meals,
                  staff, scheduling, handoff, billing, payments, reports)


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
        self.actors = ActorFactory(account_repo, account_repo, schedule_repo)
        # ---- dịch vụ TV1 ----
        self.accounts = accounts.AccountService(account_repo, app.hasher)
        self.auth = accounts.AuthService(account_repo, app.hasher, app.sessions)
        self.catalog = catalog.CatalogService(catalog_repo, rules.class_size_cap)
        self.operating = catalog.OperatingService(catalog_repo)
        self.children = children.ChildService(child_repo, enrollment)
        self.attendance = attendance.AttendanceService(attendance_repo, placement_repo, handoff_repo, self.events)
        self.placement = placement.PlacementService(placement_repo, child_repo, self.attendance, self.events,
                                                    rules.class_size_cap)
        self.menus = meals.MenuService(menu_repo, child_repo, enrollment)
        self.meals = meals.MealService(meal_repo, menu_repo, self.attendance, enrollment, handoff_repo, self.events)
        # ---- dịch vụ TV2 ----
        self.staff = staff.StaffService(staff_repo, rules.short_leave_max_working_days)
        self.schedule = scheduling.ScheduleService(schedule_repo, rules.short_leave_max_working_days)
        self.handoff = handoff.HandoffService(handoff_repo, enrollment, child_repo, self.attendance,
                                              rules.group_arrival_max)
        self.billing = billing.BillingService(billing_repo, enrollment, self.attendance, catalog_repo)
        self.payments = payments.PaymentService(payment_repo, enrollment, self.events)
        metrics = {metric.code: metric for metric in (ClassSizeMetric(sql), AttendanceMetric(sql),
                                                      RevenueMetric(sql), MealMetric(sql))}
        freshness = reports.ReportFreshness(report_repo, metrics)
        freshness.subscribe(self.events)
        self.reports = reports.ReportService(report_repo, metrics, enrollment, catalog_repo, freshness)
        # ---- mô hình đọc từng màn hình ----
        self.screens = {
            "01": AccountScreen(), "02": CatalogScreen(), "03": OperatingScreen(), "04": ChildScreen(),
            "05": PlacementScreen(), "06": StaffScreen(), "07": ScheduleScreen(), "08": HandoffScreen(),
            "09": AttendanceScreen(), "10": MenuScreen(), "11": MealScreen(), "12": BillingScreen(),
            "13": PaymentScreen(), "14": ReportScreen(report_repo, freshness.diff),
        }


class Application:
    """Điểm vào của mọi ca sử dụng; tầng HTTP và test chỉ gọi lớp này."""

    def __init__(self, settings):
        self.settings = settings
        self.database = Database(settings.database.path, settings.database.busy_timeout_seconds)
        self.hasher = PasswordHasher(settings.security.password_min_length, settings.security.scrypt_n)
        self.sessions = accounts.SessionStore(settings.security.session_minutes)
        self.actions = ActionCatalog(settings.rules.text_max_length)
        for module in ACTION_MODULES:
            self.actions.register(*module.ACTIONS)

    def prepare(self):
        return prepare_database(self.settings.database)

    # ---- ngữ cảnh người dùng ----
    def _actor(self, scope, role, context, token):
        valid(isinstance(context, dict), "Dữ liệu yêu cầu không hợp lệ.")
        session_account = None
        if token:
            session_account = self.sessions.account_for(token)
        elif not self.settings.demo.allow_role_header:
            raise AuthenticationError("Cần đăng nhập.")
        return scope.actors.build(role, context.get("date", self.settings.demo.business_day),
                                  context.get("time", self.settings.demo.business_time), session_account)

    # ---- ca sử dụng ----
    def run_action(self, screen, name, role, context, data, token=None):
        valid(isinstance(data, dict), "Dữ liệu yêu cầu không hợp lệ.")
        spec = self.actions.find(screen, name)
        with self.database.transaction() as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.allow_screen(screen)
            if actor.role not in spec.roles:
                raise PermissionDenied("Vai trò không có quyền thực hiện.")
            handler = getattr(getattr(scope, spec.service), spec.method)
            return handler(actor, spec.clean(data))

    def screen_data(self, screen, role, context, token=None):
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.allow_screen(screen)
            group = context.get("group", "")
            valid(not group or (isinstance(group, str) and group.isdecimal()), "ID lớp không hợp lệ.")
            group = int(group) if group else None
            if group and (actor.is_teacher or actor.role in GRANTED_ROLES) and screen in CLASS_SCOPED_SCREENS:
                actor.require_group(group, actor.day, actor.hour)
            view = ScreenView(actor, sql, group)
            scope.screens[screen].render(view)
            classes = scope.catalog_repo.classes()
            if screen in CLASS_SCOPED_SCREENS:
                classes = [c for c in classes if actor.group_allowed(c["id"], hour=actor.hour)]
            return {"screen": screen, "title": SCREENS[screen][0], "actor": actor.role, "panels": view.panels,
                    "actions": self.actions.visible(screen, actor.role), "groups": classes, "links": view.links}

    def reveal_pickup(self, role, context, request_id, token=None):
        with self.database.transaction(write=False) as sql:
            scope = AppScope(self, sql)
            actor = self._actor(scope, role, context, token)
            actor.allow_screen("08")
            return scope.handoff.reveal_identity(actor, request_id)

    def export(self, screen, role, context, panel_key, extension, token=None):
        """Xuất một bảng của màn hình theo đúng phạm vi người xem đang thấy."""
        exporter = ExporterFactory.create(extension)
        data = self.screen_data(screen, role, context, token)
        panel = next((p for p in data["panels"] if p["key"] == panel_key), None)
        if panel is None:
            raise NotFound("Không có bảng cần xuất trên màn hình này.")
        keys = []
        for row in panel["rows"]:
            keys.extend(key for key in row if key not in keys and not key.startswith("_"))
        content = exporter.export(panel["title"], [(key, key.replace("_", " ")) for key in keys], panel["rows"])
        return f"MH-{screen}-{panel_key}.{exporter.extension}", exporter.content_type, content

    def login(self, username, password):
        with self.database.transaction(write=False) as sql:
            return AppScope(self, sql).auth.login(username, password)

    def logout(self, token):
        self.sessions.close(token)

    def demo(self):
        return {"roles": {key: value[1] for key, value in ROLES.items()},
                "screens": {key: {"title": title, "roles": screen_roles(key)} for key, (title, _) in SCREENS.items()}}

    def health(self):
        with self.database.transaction(write=False) as sql:
            foreign_keys = sql.scalar("PRAGMA foreign_keys")
            sql.scalar("SELECT 1 FROM TRE")
        return {"ok": True, "foreign_keys": bool(foreign_keys)}
