"""Gốc ghép nối: nơi duy nhất biết lớp cụ thể nào đứng sau mỗi hợp đồng."""
import random
import time

from .data.content_files import ContentFiles
from .data.sqlite_store import SqliteStore
from .domain.ports import Clock
from .services.history import HistoryService
from .services.practice import PracticeService
from .services.study import StudyService


class SystemClock(Clock):
    def now(self):
        return int(time.time())


class App:
    def __init__(self, content, store, clock=None, rng=None):
        clock = clock or SystemClock()
        self.catalog = content.load()
        self.store = store
        self.history = HistoryService(self.catalog, store)
        self.practice = PracticeService(self.catalog, store, clock, self.history, rng or random.SystemRandom())
        self.study = StudyService(self.catalog, store, clock, self.history, self.practice)


def build(content_folder, database, clock=None, rng=None):
    return App(ContentFiles(content_folder), SqliteStore(database), clock, rng)
