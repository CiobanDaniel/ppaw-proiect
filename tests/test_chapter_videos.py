import unittest

from backend.chapter_videos import byte_range


class VideoRangeTests(unittest.TestCase):
    def test_ranges(self):
        self.assertEqual(byte_range('bytes=0-4', 10), (0, 4))
        self.assertEqual(byte_range('bytes=8-', 10), (8, 9))
        self.assertEqual(byte_range('bytes=-3', 10), (7, 9))
        self.assertEqual(byte_range('bytes=2-100', 10), (2, 9))

    def test_invalid_ranges(self):
        for value in ('bytes=-', 'bytes=-0', 'bytes=10-', 'bytes=4-2', 'bytes=0-1,4-5', 'items=1-2'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                byte_range(value, 10)
