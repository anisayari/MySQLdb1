"""Exercise the real Python converter table without a C extension or server."""

import os
import random
import struct
import sys
import types
import unittest
from decimal import Decimal, localcontext


def load_converters():
    # Keep a process running other DB-API tests isolated from our stubs.
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    names = ('_mysql', '_mysql_exceptions', 'MySQLdb', 'MySQLdb.times',
             'MySQLdb.constants', 'MySQLdb.constants.FLAG',
             'MySQLdb.constants.FIELD_TYPE', 'MySQLdb.converters')
    previous = {}
    sys.path.insert(0, root)
    try:
        for name in names:
            if name in sys.modules:
                previous[name] = sys.modules.pop(name)
        package = types.ModuleType('MySQLdb')
        package.__path__ = [os.path.join(root, 'MySQLdb')]
        sys.modules['MySQLdb'] = package
        extension = types.ModuleType('_mysql')
        for attr in ('string_literal', 'escape_sequence', 'escape_dict', 'escape', 'NULL'):
            setattr(extension, attr, None)
        sys.modules['_mysql'] = extension
        from MySQLdb import converters
        return converters
    finally:
        for name in names:
            sys.modules.pop(name, None)
        sys.modules.update(previous)
        del sys.path[0]


converters = load_converters()


class NumericConversionTests(unittest.TestCase):
    def test_float_roundtrip_including_signed_zero(self):
        encode = converters.conversions[float]
        for number in (1.0000000000000002, -0.0, 9007199254740991.0,
                       1.7976931348623157e308, -2.2250738585072014e-308,
                       4.9406564584124654e-324):
            value = float(encode(number, {}))
            self.assertEqual(struct.pack('!d', number), struct.pack('!d', value))

    def test_finite_binary64_patterns_roundtrip_without_losing_bits(self):
        random_bits = random.Random(190)
        encode = converters.conversions[float]
        for _ in range(25000):
            bits = random_bits.getrandbits(64)
            if (bits >> 52) & 0x7ff == 0x7ff:
                continue  # infinities and NaNs have a separate rejection test
            original = struct.pack('!Q', bits)
            number = struct.unpack('!d', original)[0]
            self.assertEqual(struct.pack('!d', float(encode(number, {}))), original)

    def test_decimal_columns_accept_ascii_bytes_and_keep_trailing_zeros(self):
        text = '-123456789012345678901234567890.0000012300'
        expected = Decimal(text)
        for field in (converters.FIELD_TYPE.DECIMAL, converters.FIELD_TYPE.NEWDECIMAL):
            for raw in (text, text.encode('ascii')):
                with localcontext() as context:
                    context.prec = 3
                    value = converters.conversions[field](raw)
                    self.assertEqual(value.as_tuple(), expected.as_tuple())
                    self.assertEqual(converters.conversions[Decimal](value, {}), text)

    def test_exponents_and_extreme_input(self):
        encode = converters.conversions[Decimal]
        self.assertEqual(encode(Decimal('1E+8'), {}), '100000000')
        self.assertEqual(encode(Decimal('1.230E-15'), {}), '0.000000000000001230')
        self.assertLess(len(encode(Decimal('1E+1000000'), {})), 30)

    def test_nonfinite_numbers_are_rejected_before_submission(self):
        for kind in (float, Decimal):
            for value in ('NaN', 'Infinity', '-Infinity'):
                self.assertRaises(converters.ProgrammingError,
                                  converters.conversions[kind], kind(value), {})
        self.assertRaises(converters.ProgrammingError, converters.conversions[Decimal], Decimal('sNaN'), {})


if __name__ == '__main__':
    unittest.main()
