import unittest
from unittest.mock import patch

import bot


class PiratesTokenTests(unittest.TestCase):
    def setUp(self):
        self.original_boost = dict(bot.pirates_token_boost)

    def tearDown(self):
        bot.pirates_token_boost.clear()
        bot.pirates_token_boost.update(self.original_boost)

    def test_base_probability_uses_exact_integer_range(self):
        with patch.object(bot.random, "randrange", return_value=0) as randrange:
            self.assertTrue(bot.is_pirates_token_hit(1.0))
        randrange.assert_called_once_with(137_500)

    def test_one_point_five_probability_uses_exact_integer_ratio(self):
        with patch.object(bot.random, "randrange", return_value=2) as randrange:
            self.assertTrue(bot.is_pirates_token_hit(1.5))
        randrange.assert_called_once_with(275_000)
        with patch.object(bot.random, "randrange", return_value=3):
            self.assertFalse(bot.is_pirates_token_hit(1.5))

    def test_ten_times_probability_uses_exact_integer_range(self):
        with patch.object(bot.random, "randrange", return_value=9) as randrange:
            self.assertTrue(bot.is_pirates_token_hit(10.0))
        randrange.assert_called_once_with(137_500)
        with patch.object(bot.random, "randrange", return_value=10):
            self.assertFalse(bot.is_pirates_token_hit(10.0))

    def test_boost_expires_automatically(self):
        bot.pirates_token_boost.clear()
        bot.pirates_token_boost.update({"multiplier": 10.0, "ends_at": 2000})
        with patch.object(bot, "save_json") as save_json:
            self.assertEqual(bot.get_pirates_token_multiplier(now=2001), 1.0)
        self.assertEqual(bot.pirates_token_boost, {})
        save_json.assert_called_once_with(bot.PIRATES_TOKEN_BOOST_FILE, {})

    def test_active_boost_is_returned(self):
        bot.pirates_token_boost.clear()
        bot.pirates_token_boost.update({"multiplier": 1.5, "ends_at": 2000})
        self.assertEqual(bot.get_pirates_token_multiplier(now=1000), 1.5)

    def test_setting_boost_persists_end_time(self):
        with patch.object(bot, "save_json") as save_json:
            ends_at = bot.set_pirates_token_boost(10.0, 2, now=1000)
        self.assertEqual(ends_at, 8200)
        self.assertEqual(bot.pirates_token_boost, {"multiplier": 10.0, "ends_at": 8200})
        save_json.assert_called_once_with(
            bot.PIRATES_TOKEN_BOOST_FILE, bot.pirates_token_boost
        )


if __name__ == "__main__":
    unittest.main()
