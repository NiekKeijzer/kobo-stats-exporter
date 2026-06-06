from dataclasses import dataclass, field


@dataclass
class BookProgress:
    title: str
    percent: float  # ___PercentRead
    num_pages: int  # ___NumPages
    pages_read: int  # round(percent / 100 * num_pages)


@dataclass
class FinishedBook:
    title: str
    author: str
    finished: str  # LastReadTime as returned by SQLite


@dataclass
class Stats:
    # Current book
    current_book: str = "Unknown"
    current_author: str = ""
    current_percent: float = 0.0
    current_pages_total: int = 0
    current_pages_read: int = 0
    # Reading time (from Activity table — timestamped at source, no snapshot needed)
    minutes_read_today: float = 0.0
    minutes_read_yesterday: float = 0.0
    books_touched_today: int = 0
    # Per-book progress — used for snapshot diff, not published directly
    book_progress: dict[str, BookProgress] = field(default_factory=dict)
    # Recently finished — collected for future use
    recently_finished: list[FinishedBook] = field(default_factory=list)
    # Computed after snapshot diff
    pages_read_today: int = 0
