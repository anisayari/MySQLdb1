"""times module

This module provides some Date and Time classes for dealing with MySQL data.

Use Python datetime module to handle date and time columns."""

import re
from time import localtime
from datetime import date, datetime, time, timedelta

Date = date
Time = time
TimeDelta = timedelta
Timestamp = datetime

DateTimeDeltaType = timedelta
DateTimeType = datetime

def DateFromTicks(ticks):
    """Convert UNIX ticks into a date instance."""
    return date(*localtime(ticks)[:3])

def TimeFromTicks(ticks):
    """Convert UNIX ticks into a time instance."""
    return time(*localtime(ticks)[3:6])

def TimestampFromTicks(ticks):
    """Convert UNIX ticks into a datetime instance."""
    return datetime(*localtime(ticks)[:6])

format_TIME = format_DATE = str

def format_TIMEDELTA(v):
    """Format a signed MySQL TIME with total hours and exact microseconds."""
    sign = ''
    # datetime stores -00:00:00.1 as -1 day plus 23:59:59.9.
    if v.days < 0:
        sign = '-'
        v = -v
    hours, seconds = divmod(v.seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    result = '%s%02d:%02d:%02d' % (sign, v.days * 24 + hours, minutes, seconds)
    if v.microseconds:
        result += '.%06d' % v.microseconds
    return result


def format_TIMESTAMP(d):
    return d.isoformat(" ")


def _text(value):
    """Accept text and the ASCII bytes returned by binary cursors."""
    if isinstance(value, type(u'')) or isinstance(value, str):
        return value
    try:
        return value.decode('ascii')
    except (AttributeError, UnicodeError):
        return ''


_CLOCK = re.compile(r'^([0-9]+):([0-9]{1,2}):([0-9]{1,2})(?:\.([0-9]{1,6}))?\Z')


def _clock_parts(value):
    match = _CLOCK.match(value)
    if not match:
        raise ValueError('Invalid TIME')
    hours, minutes, seconds = map(int, match.groups()[:3])
    if minutes > 59 or seconds > 59:
        raise ValueError('Invalid minutes or seconds')
    micros = int((match.group(4) or '').ljust(6, '0'))
    return hours, minutes, seconds, micros


def DateTime_or_None(s):
    s = _text(s)
    if ' ' in s:
        sep = ' '
    elif 'T' in s:
        sep = 'T'
    else:
        return Date_or_None(s)
    d, t = s.split(sep, 1)
    day = Date_or_None(d)
    clock = Time_or_None(t)
    if day is not None and clock is not None:
        return datetime.combine(day, clock)
    return None


def TimeDelta_or_None(s):
    s = _text(s)
    # Retain the sign separately: int('-00') loses it.
    negative = s.startswith('-')
    if negative or s.startswith('+'):
        s = s[1:]
    try:
        h, m, sec, micros = _clock_parts(s)
        delta = timedelta(hours=h, minutes=m, seconds=sec, microseconds=micros)
        if negative:
            return -delta
        return delta
    except (ValueError, OverflowError):
        return None


def Time_or_None(s):
    try:
        return time(*_clock_parts(_text(s)))
    except (ValueError, OverflowError):
        return None


def Date_or_None(s):
    try:
        return date(*[int(x) for x in _text(s).split('-', 2)])
    except (ValueError, TypeError, OverflowError):
        return None


def DateTime2literal(d, c):
    """Format a DateTime object as an ISO timestamp."""
    from _mysql import string_literal
    return string_literal(format_TIMESTAMP(d), c)


def DateTimeDelta2literal(d, c):
    """Format a DateTimeDelta object as a time."""
    from _mysql import string_literal
    return string_literal(format_TIMEDELTA(d), c)


def mysql_timestamp_converter(s):
    """Convert modern and compact legacy TIMESTAMP values."""
    s = _text(s)
    if s[4:5] == '-':
        return DateTime_or_None(s)
    if len(s) not in (8, 10, 12, 14) or not s.isdigit():
        return None
    s = s.ljust(14, '0')
    try:
        parts = [int(s[:4])] + [int(s[i:i+2]) for i in range(4, 14, 2)]
        return Timestamp(*parts)
    except (ValueError, OverflowError):
        return None
