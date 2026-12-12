"""Pure converter tests. No MySQL server or C extension is needed."""

import os
import sys
import unittest
from datetime import date, datetime, time, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'MySQLdb'))
try:
    import times
finally:
    del sys.path[0]


class TimeConversionTests(unittest.TestCase):
    def test_negative_subhour(self):
        self.assertEqual(times.TimeDelta_or_None('-00:30:01.2'),
                         -timedelta(minutes=30, seconds=1, microseconds=200000))
        self.assertEqual(times.TimeDelta_or_None('-00:00:00.000001'),
                         -timedelta(microseconds=1))

    def test_roundtrip(self):
        for text in ('00:00:00', '09:07:03', '838:59:59', '-25:01:02.345600',
                     '-00:00:00.000001', '27:20:15.000010'):
            delta = times.TimeDelta_or_None(text)
            self.assertEqual(times.format_TIMEDELTA(delta), text)

    def test_clock_and_duration_have_different_ranges(self):
        self.assertEqual(times.Time_or_None('12:34:56.001'), time(12, 34, 56, 1000))
        self.assertEqual(times.Time_or_None('25:00:00'), None)
        self.assertEqual(times.Time_or_None('-00:10:00'), None)
        self.assertEqual(times.TimeDelta_or_None('25:00:00'), timedelta(hours=25))

    def test_bad_values_are_not_normalized(self):
        for invalid in ('12:90:10', '00:00:60', '00:00:00.0000001', '1:2:',
                        '1:-1:0', '1:2:3.', 'x', None, '9' * 40 + ':00:00'):
            self.assertEqual(times.Time_or_None(invalid), None)
            self.assertEqual(times.TimeDelta_or_None(invalid), None)

    def test_dates_and_timestamps(self):
        self.assertEqual(times.DateTime_or_None('2024-02-29'), date(2024, 2, 29))
        for value in ('2024-02-29 11:22:33.4', u'2024-02-29T11:22:33.4',
                      '2024-02-29 11:22:33.4'.encode('ascii')):
            self.assertEqual(times.mysql_timestamp_converter(value),
                             datetime(2024, 2, 29, 11, 22, 33, 400000))
        self.assertEqual(times.mysql_timestamp_converter('20240229'),
                         datetime(2024, 2, 29))
        self.assertEqual(times.mysql_timestamp_converter('20240229112233'),
                         datetime(2024, 2, 29, 11, 22, 33))

    def test_bad_timestamps(self):
        for invalid in ('', None, '0000-00-00', '2023-02-29', '2024-02-29 09:30',
                        '2000', '20010101xx', '202402291122335'):
            self.assertEqual(times.mysql_timestamp_converter(invalid), None)


if __name__ == '__main__':
    unittest.main()
