from datetime import date, datetime


def days_until(date_str: str | None) -> int | None:
    if not date_str:
        return None
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        return (d - date.today()).days
    except ValueError:
        return None


def days_since(date_str: str | None) -> int:
    if not date_str:
        return 999
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d").date()
        return (date.today() - d).days
    except ValueError:
        return 999


def format_date(date_str: str | None, fmt: str = "%d %b %Y") -> str:
    if not date_str:
        return "—"
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime(fmt)
    except ValueError:
        return date_str


def today_str() -> str:
    return date.today().isoformat()
