import unittest
from unittest.mock import patch

import bot


class PiratesTokenTests(unittest.TestCase):
    def setUp(self):
        self.original_boost = dict(bot.pirates_token_boost)
        self.original_cooldown = dict(bot.pirates_token_last_used)
        self.original_force = dict(bot.pirates_token_force)
        self.original_omikuji_cooldown = dict(bot.last_used)
        self.original_message_cooldown = dict(bot.message_cooldown)

    def tearDown(self):
        bot.pirates_token_boost.clear()
        bot.pirates_token_boost.update(self.original_boost)
        bot.pirates_token_last_used.clear()
        bot.pirates_token_last_used.update(self.original_cooldown)
        bot.pirates_token_force.clear()
        bot.pirates_token_force.update(self.original_force)
        bot.last_used.clear()
        bot.last_used.update(self.original_omikuji_cooldown)
        bot.message_cooldown.clear()
        bot.message_cooldown.update(self.original_message_cooldown)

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

    def test_token_cooldown_is_ten_minutes(self):
        bot.pirates_token_last_used.clear()
        bot.pirates_token_last_used["123"] = 1000
        self.assertEqual(bot.get_pirates_token_cooldown_remaining("123", now=1000), 600)
        self.assertEqual(bot.get_pirates_token_cooldown_remaining("123", now=1599), 1)
        self.assertEqual(bot.get_pirates_token_cooldown_remaining("123", now=1600), 0)

    def test_user_without_token_history_has_no_cooldown(self):
        bot.pirates_token_last_used.clear()
        self.assertEqual(bot.get_pirates_token_cooldown_remaining("123", now=1000), 0)

    def test_forced_token_is_consumed_only_once(self):
        bot.pirates_token_force.clear()
        with patch.object(bot, "save_json") as save_json:
            bot.set_forced_pirates_token(123)
            self.assertTrue(bot.consume_forced_pirates_token(123))
            self.assertFalse(bot.consume_forced_pirates_token(123))
        self.assertEqual(bot.pirates_token_force, {})
        self.assertEqual(save_json.call_count, 2)

    def test_clear_user_cooldowns_clears_both(self):
        bot.last_used.clear()
        bot.pirates_token_last_used.clear()
        bot.message_cooldown.clear()
        bot.last_used["123"] = 1000
        bot.pirates_token_last_used["123"] = 1000
        bot.message_cooldown["123"] = 1000
        with patch.object(bot, "save_json") as save_json:
            result = bot.clear_user_cooldowns(123)
        self.assertEqual(result, (True, True))
        self.assertNotIn("123", bot.last_used)
        self.assertNotIn("123", bot.pirates_token_last_used)
        self.assertNotIn("123", bot.message_cooldown)
        self.assertEqual(save_json.call_count, 2)

    def test_winning_embed_is_gold_and_contains_required_message(self):
        embed = bot.make_pirates_token_result_embed(True)
        self.assertEqual(embed.color, bot.discord.Color.gold())
        self.assertIn("パイレーツトークンを見つけた！", embed.description)
        self.assertIn("LEGENDARY TREASURE", embed.fields[0].name)

    def test_losing_embed_contains_exact_message(self):
        embed = bot.make_pirates_token_result_embed(False)
        self.assertEqual(embed.description, "トークンは出なかった。")
        self.assertEqual(embed.color, bot.discord.Color.dark_grey())


if __name__ == "__main__":
    unittest.main()
