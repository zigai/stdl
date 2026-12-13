import random
import time
import warnings
from collections.abc import Generator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo


def parse_datetime_str(timestr: str) -> datetime:
    """Parse a date/time string with `dateutil.parser.parse`."""
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message=r"datetime\.datetime\.utcfromtimestamp\(\) is deprecated.*",
            category=DeprecationWarning,
            module=r"dateutil\.tz\.tz",
        )
        from dateutil.parser import parse

    return parse(timestr)


local_timezone: tzinfo | None = datetime.now().astimezone().tzinfo
DATE_FMT_CHARS = frozenset("Ymd")


def _validated_date_fmt(fmt: str) -> str:
    if len(fmt) != 3 or set(fmt) != DATE_FMT_CHARS:
        raise ValueError("fmt must contain exactly one each of 'Y', 'm', and 'd'")

    return fmt


@dataclass
class TimerStop:
    total: timedelta
    since_last: timedelta
    at: float
    label: str | None = None

    def __str__(self) -> str:
        if self.label is None:
            return f"total={self.total}, since_last=({self.since_last}), at={datetime_fmt(self.at)}"

        return f"{self.label} | total={self.total}, since_last={self.since_last}, at={datetime_fmt(self.at)}"

    def total_seconds(self, *, r: int | None = None) -> float:
        seconds = self.total.total_seconds()
        if r is not None:
            return round(seconds, r)

        return seconds


class Timer:
    """A simple timer class that keeps track of all the stops."""

    def __init__(self, *, ms: bool = True) -> None:
        self.ms = ms
        self.reset()

    def stop(self, label: str | None = None) -> TimerStop:
        """
        Stop the timer.

        Args:
            label (str | None, optional): Label for the stop.

        Returns:
            TimerStop: The stop data
        """
        t = time.perf_counter()
        elapsed_total = t - self.start
        since_last = t - self.stops[-1].at if self.stops else 0
        if not self.ms:
            elapsed_total = round(elapsed_total)
            since_last = round(since_last)

        elapsed_total = timedelta(seconds=elapsed_total)
        since_last = timedelta(seconds=since_last)

        timer_stop = TimerStop(
            total=elapsed_total,
            since_last=since_last,
            at=t,
            label=label,
        )
        self.stops.append(timer_stop)

        return timer_stop

    def taken_seconds(self, r: int | None = None) -> float:
        """Returns the total time taken by the timer in seconds."""
        return self.stop().total_seconds(r=r)

    def taken(self) -> timedelta:
        """Returns the total time taken by the timer as timedelta."""
        return self.stop().total

    def reset(self) -> None:
        """Reset the timer."""
        self.start = time.perf_counter()
        self.stops: list[TimerStop] = [
            TimerStop(
                total=timedelta(seconds=0),
                since_last=timedelta(seconds=0),
                at=self.start,
                label="start",
            )
        ]


def datetime_fmt(
    d: str | float | int | datetime | None = None,
    fmt: str = "Ymd",
    dsep: str = "-",
    tsep: str = ":",
    *,
    ms: bool = False,
    utc: bool = True,
) -> str:
    """
    Format date and time.

    Args:
        d (str | float | None | datetime, optional): Input datetime. Defaults to current date and time.
        fmt (str, optional): Date format.
        dsep (str, optional): Date values separator.
        tsep (str, optional): Time values separator.
        ms (bool, optional): include milliseconds.
        utc (bool, optional):  Use the UTC timezone when building a datetime object from a timestamp.

    Raises:
        TypeError: Raises TypeError if the type of ``d`` is not one of the following: float, str, None, datetime, int

    Returns:
        str: Formatted date and time.

    Example:
        ```python
        >>> fmt_datetime()
        '2022-11-22 22:40:04' # current date and time
        >>> fmt_datetime(0)
        "1970-01-01 00:00:00"
        >>> fmt_datetime(0, fmt="dmY", dsep="/")
        "01/01/1970 00:00:00"
        ```
    """
    if d is None:
        d = datetime.fromtimestamp(time.time(), tz=UTC if utc else None)

    elif isinstance(d, str):
        d = parse_datetime_str(d)
    elif isinstance(d, (float, int)):
        d = datetime.fromtimestamp(d, tz=UTC if utc else None)
    elif isinstance(d, datetime):
        pass
    else:
        raise TypeError(type(d))

    fmt = _validated_date_fmt(fmt)
    date_fmt = f"%{fmt[0]}{dsep}%{fmt[1]}{dsep}%{fmt[2]}"
    time_fmt = f"%H{tsep}%M{tsep}%S"
    if ms:
        time_fmt += ".%f"
    dt_str = d.strftime(f"{date_fmt} {time_fmt}")

    return dt_str[:-3] if ms else dt_str


def time_fmt(
    t: float | datetime | int | None = None, sep: str = ":", *, ms: bool = False, utc: bool = True
) -> str:
    """
    Format time.

    Args:
        t (float | datetime | int | None, optional): Input time. Defaults to current time.
        sep (str, optional): Character(s) that separates hours, minutes, seconds...
        ms (bool, optional): include milliseconds.
        utc (bool, optional): Use the UTC timezone when building a time object from a timestamp.

    Raises:
        TypeError: Raises TypeError if the type of ``t`` is not one of the following: float, None, datetime, int

    Returns:
        str: Formatted time.
    """
    if t is None:
        tm = datetime.fromtimestamp(time.time(), tz=UTC if utc else None)
    elif isinstance(t, datetime):
        tm = t.time()
    elif isinstance(t, (int, float)):
        tm = datetime.fromtimestamp(t, tz=UTC if utc else None)
    else:
        raise TypeError(type(t))

    ts = tm.strftime(f"%H{sep}%M{sep}%S")
    if ms:
        ms_str = f"{int(tm.microsecond / 1000)}".zfill(3)
        ts = f"{ts}.{ms_str}"

    return ts


def date_fmt(
    d: float | date | datetime | int | None = None,
    fmt: str = "Ymd",
    sep: str = "-",
) -> str:
    """
    Format date.

    Args:
        d (float | date | datetime | int | None ): Input date. Defaults to current date.
        fmt (str, optional): Date format.
        sep (str, optional): Character(s) that separates days, months and years.

    Raises:
        TypeError: Raises TypeError if the type of ``d`` is not one of the following: float, None, date, datetime, int

    Returns:
        str: Formatted date.

    Example:
        ```python
        >>> fmt_date(date(2022,11,22))
        '2022-11-22'
        >>> fmt_date(date(2022,11,22), sep="/")
        '2022/11/22'
        >>> fmt_date(date(2022,11,22), sep="/", fmt="dmY")
        '22/11/2022'
        >>> fmt_date()
        '2022-11-22'
        ```
    """
    if d is None:
        d = datetime.fromtimestamp(time.time(), tz=UTC).date()
    elif isinstance(d, (float, int)):
        d = datetime.fromtimestamp(d, tz=UTC).date()
    elif isinstance(d, datetime):
        d = d.date()
    elif isinstance(d, date):
        pass
    else:
        raise TypeError(type(d))

    fmt = _validated_date_fmt(fmt)

    return d.strftime(f"%{fmt[0]}{sep}%{fmt[1]}{sep}%{fmt[2]}")


def date_range(start: date, end: date) -> Generator[date, None, None]:
    """
    Return a generator for dates between ``start`` and ``end``.

    Example:
        ```python
        >>> for i in date_range(date(2022,11,19), date(2022,11,22)): print(i)
        2022-11-19
        2022-11-20
        2022-11-21
        ```
    """
    for n in range((end - start).days):
        yield start + timedelta(n)


def datetime_range(
    start: datetime,
    end: datetime,
    step: timedelta,
) -> Generator[datetime, None, None]:
    """
    Returns a generator for datetimes between ``start`` and ``end`` with a given ``step``.

    Example:
        ```python
        >>> for dt in datetime_range(
        ...     datetime(2026, 1, 27, 0, 0),
        ...     datetime(2026, 1, 27, 3, 0),
        ...     timedelta(hours=1)
        ... ):
        ...     print(dt)
        2026-01-27 00:00:00
        2026-01-27 01:00:00
        2026-01-27 02:00:00
        ```
    """
    current = start

    if step.total_seconds() == 0:
        raise ValueError("step cannot be zero")

    if step.total_seconds() > 0:
        while current < end:
            yield current
            current += step
    else:
        while current > end:
            yield current
            current += step


def sleep(lo: float, hi: float | None = None) -> float:
    """
    Sleeps for a random duration within a specified range.

    Args:
        lo (float): The lower bound of the sleep duration range (inclusive).
        hi (float, optional): The upper bound of the sleep duration range (inclusive). If not provided, the function will sleep for the exact duration specified by `lo`.

    Returns:
        float: The actual sleep duration.

    Raises:
        ValueError: If `hi` is provided and `lo` is greater than `hi`.
    """
    if hi is None:
        time.sleep(lo)
        return lo

    if lo > hi:
        raise ValueError(f"Minimum sleep time is higher that maximum. {(lo, hi)}")

    t = random.uniform(lo, hi)
    time.sleep(t)

    return t


def seconds_to_hms(time: int | float, ms: bool = False) -> str:
    """
    Convert time in seconds to a string in the format HH:MM:SS[.mmm].

    Example:
        >>> seconds_to_hms(123.456)
        '00:02:03'
        >>> seconds_to_hms(123.456, ms=True)
        '00:02:03.456'
        >>> seconds_to_hms(-123.456, ms=True)
        '-00:02:03.456'
    """
    sign = "-" if time < 0 else ""
    time = abs(time)

    if ms:
        total_millis = round(time * 1000)
        total_seconds, millis = divmod(total_millis, 1000)
        s = total_seconds % 60
        m = (total_seconds // 60) % 60
        h = total_seconds // 3600

        return f"{sign}{h:02d}:{m:02d}:{s:02d}.{millis:03d}"

    s = int(time % 60)
    m = int((time // 60) % 60)
    h = int(time // 3600)
    return f"{sign}{h:02d}:{m:02d}:{s:02d}"


def _parse_milliseconds(second_part: str, original_time: str, ms: bool) -> tuple[str, float]:
    if ms and "." in second_part:
        second_part, millis_str = second_part.split(".", 1)
        if not millis_str.isdigit():
            raise ValueError(f"Invalid milliseconds in time: '{original_time}'")

        return second_part, int(millis_str) / (10 ** len(millis_str))

    return second_part, 0.0


def _to_seconds_with_minutes(parts: list[str]) -> int:
    minute_part, second_part = parts
    minutes = int(minute_part)
    seconds = int(second_part)
    if seconds >= 60:
        raise ValueError(f"Seconds ({seconds}) must be < 60.")

    return minutes * 60 + seconds


def _to_seconds_with_hours(parts: list[str]) -> int:
    hour_part, minute_part, second_part = parts
    hours = int(hour_part)
    minutes = int(minute_part)
    seconds = int(second_part)
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"Minutes ({minutes}) or seconds ({seconds}) must be < 60.")

    return hours * 3600 + minutes * 60 + seconds


def hms_to_seconds(time: str, ms: bool = False) -> float | None:
    """
    Converts a string in the format HH:MM:SS[.mmm] or h:m:s or m:s to time in seconds.

    Example:
        >>> hms_to_seconds('00:02:03')
        123.0
        >>> hms_to_seconds('00:02:03.456', ms=True)
        123.456
    """
    if time is None:
        return None

    negative = False
    time = time.strip()
    if time.startswith("-"):
        negative = True
        time = time[1:]

    parts = time.split(":")
    if len(parts) == 1:
        if parts[0].startswith(("+", "-")):
            raise ValueError(f"Invalid time value: '{time}'")

        result = float(parts[0])

        return -result if negative else result

    parts[-1], time_millis = _parse_milliseconds(parts[-1], time, ms)

    if len(parts) not in (2, 3):
        raise ValueError("Invalid number of time segments.")

    total = _to_seconds_with_minutes(parts) if len(parts) == 2 else _to_seconds_with_hours(parts)

    result = total + time_millis

    return -result if negative else result


__all__ = [
    "Timer",
    "date",
    "date_fmt",
    "date_range",
    "datetime",
    "datetime_fmt",
    "datetime_range",
    "hms_to_seconds",
    "local_timezone",
    "parse_datetime_str",
    "seconds_to_hms",
    "sleep",
    "time",
    "time_fmt",
    "timezone",
]
