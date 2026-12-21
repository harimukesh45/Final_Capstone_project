from datetime import datetime, timedelta
from exception.custom_exceptions import InvalidInput


def clean(value, limit=100):
    value = str(value or "").strip()
    if not value or not value.isprintable() or len(value.encode("utf-16-le")) > limit * 2:
        raise InvalidInput(f"Enter text between 1 and {limit} characters.")
    return value


def number(value, maximum=2147483647):
    try:
        result = int(str(value).strip())
    except ValueError:
        raise InvalidInput("Enter a whole number.") from None
    if not 1 <= result <= maximum:
        raise InvalidInput(f"Enter a number from 1 to {maximum}.")
    return result


def date_range(start, end):
    try:
        first = datetime.strptime(start, "%Y-%m-%d")
        after = datetime.strptime(end, "%Y-%m-%d") + timedelta(days=1)
    except (ValueError, OverflowError):
        raise InvalidInput("Use valid YYYY-MM-DD dates.") from None
    if first >= after:
        raise InvalidInput("Start date must be on or before the end date.")
    return first, after
