"""Shared strict numeric and information-time contracts for research and inference."""
import datetime
import math
import re


def nonnegative_integer(value, name):
    if isinstance(value, bool):
        raise ValueError(f'{name} must be a nonnegative integer')
    try:
        number=float(value)
    except (ValueError, TypeError, OverflowError) as error:
        raise ValueError(f'{name} must be a nonnegative integer') from error
    if not math.isfinite(number) or number<0 or not number.is_integer():
        raise ValueError(f'{name} must be a nonnegative integer')
    return int(number)


def calendar_day(value):
    text=str(value)
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):
        raise ValueError('Fixture date must be an ISO calendar day (YYYY-MM-DD)')
    try:return datetime.date.fromisoformat(text)
    except ValueError as error:raise ValueError('Invalid fixture calendar day') from error


def aware_utc(value):
    try:
        timestamp=datetime.datetime.fromisoformat(str(value).replace('Z','+00:00'))
    except (ValueError,TypeError) as error:
        raise ValueError('Expected a valid timestamp with an explicit timezone') from error
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError('Timestamp must include an explicit timezone')
    return timestamp.astimezone(datetime.timezone.utc)


def https_source(value):
    from urllib.parse import urlsplit
    try:
        parsed=urlsplit(str(value))
        return parsed.scheme=='https' and bool(parsed.hostname) and not any(c.isspace() for c in str(value))
    except ValueError:return False


def league_day(value):
    """Date-only inputs are league days; aware timestamps resolve to Philippine dates."""
    text=str(value)
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',text):return calendar_day(text)
    from zoneinfo import ZoneInfo
    return aware_utc(value).astimezone(ZoneInfo('Asia/Manila')).date()
