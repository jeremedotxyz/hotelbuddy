"""
signal / scraper — test suite
------------------------------
Runs fully without API keys using mock data.

    python test_scraper.py
"""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import scraper

MOCK_REVIEWS = [
    {"id": "r1", "text": "WiFi was blazing — ran a speed test and got 450 Mbps. Perfect for remote work."},
    {"id": "r2", "text": "Internet was decent, maybe 80 Mbps? Dropped a few times in the evening."},
    {"id": "r3", "text": "Great breakfast but WiFi was terrible. Couldn't load email. Super slow."},
    {"id": "r4", "text": "Good location. WiFi was fine for Netflix."},
    {"id": "r5", "text": "Nice room, friendly staff."},  # No WiFi mention
]

MOCK_EXTRACTION = [
    {"wifi_mentioned": True,  "speed_mbps": 450,  "speed_confidence": "measured",  "sentiment": "excellent", "sentiment_score": 0.95, "keywords": ["WiFi", "450 Mbps"],       "raw_mention": "got 450 Mbps. Perfect for remote work."},
    {"wifi_mentioned": True,  "speed_mbps": 80,   "speed_confidence": "estimated", "sentiment": "acceptable","sentiment_score": 0.30, "keywords": ["Internet", "80 Mbps"],      "raw_mention": "maybe 80 Mbps? Dropped a few times"},
    {"wifi_mentioned": True,  "speed_mbps": None, "speed_confidence": None,        "sentiment": "terrible",  "sentiment_score":-0.90, "keywords": ["WiFi", "terrible", "slow"], "raw_mention": "WiFi was terrible."},
    {"wifi_mentioned": True,  "speed_mbps": None, "speed_confidence": "inferred",  "sentiment": "good",      "sentiment_score": 0.50, "keywords": ["WiFi", "Netflix"],          "raw_mention": "WiFi was fine for Netflix."},
    {"wifi_mentioned": False, "speed_mbps": None, "speed_confidence": None,        "sentiment": None,        "sentiment_score": None, "keywords": [],                            "raw_mention": None},
]


class TestHelpers(unittest.TestCase):

    def test_make_id_deterministic(self):
        self.assertEqual(scraper.make_id("a", "b"), scraper.make_id("a", "b"))

    def test_make_id_unique(self):
        self.assertNotEqual(scraper.make_id("hotel1"), scraper.make_id("hotel2"))

    def test_make_id_length(self):
        self.assertEqual(len(scraper.make_id("x")), 16)


class TestWifiScore(unittest.TestCase):

    def test_high_speed_and_sentiment(self):
        score = scraper.compute_wifi_score(500, 0.9, 10)
        self.assertGreater(score, 80)
        self.assertLessEqual(score, 100)

    def test_low_speed_bad_sentiment(self):
        score = scraper.compute_wifi_score(20, -0.8, 2)
        self.assertLess(score, 40)

    def test_no_data_returns_zero(self):
        self.assertEqual(scraper.compute_wifi_score(None, None, 0), 0)

    def test_score_capped_at_100(self):
        score = scraper.compute_wifi_score(9999, 1.0, 99)
        self.assertEqual(score, 100)

    def test_speed_only(self):
        score = scraper.compute_wifi_score(200, None, 0)
        self.assertGreater(score, 0)


class TestUseCaseTags(unittest.TestCase):

    def test_remote_work_and_gigabit(self):
        tags = scraper.infer_use_case_tags(350, "excellent", "Grand Hotel", "Portland, OR")
        self.assertIn("gigabit-tier", tags)
        self.assertIn("remote-work", tags)
        self.assertIn("reliable", tags)

    def test_budget_and_hiker(self):
        tags = scraper.infer_use_case_tags(90, "acceptable", "Trailhead Hostel", "Cascade Locks, OR")
        self.assertIn("hiker-friendly", tags)
        self.assertIn("budget", tags)

    def test_avoid_for_work(self):
        tags = scraper.infer_use_case_tags(10, "terrible", "Some Hotel", "NYC")
        self.assertIn("avoid-for-work", tags)

    def test_limited_bandwidth(self):
        tags = scraper.infer_use_case_tags(30, "poor", "Roadside Inn", "Rural, OR")
        self.assertIn("limited-bandwidth", tags)

    def test_no_duplicates(self):
        tags = scraper.infer_use_case_tags(400, "excellent", "Hostel Express", "PDX")
        self.assertEqual(len(tags), len(set(tags)))


class TestDatabase(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self._original = scraper.DB_PATH
        scraper.DB_PATH = Path(self.tmp.name)
        scraper.init_db()

    def tearDown(self):
        scraper.DB_PATH = self._original
        Path(self.tmp.name).unlink(missing_ok=True)

    def test_tables_created(self):
        conn = scraper.get_db()
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        self.assertIn("hotels", tables)
        self.assertIn("reviews", tables)
        self.assertIn("wifi_signals", tables)
        self.assertIn("hotel_wifi_summary", tables)
        conn.close()

    def test_insert_and_retrieve_hotel(self):
        conn = scraper.get_db()
        hid  = scraper.make_id("place_test")
        conn.execute("INSERT INTO hotels (id, place_id, name, city) VALUES (?, ?, ?, ?)",
                     (hid, "place_test", "Test Hotel", "Portland"))
        conn.commit()
        row = conn.execute("SELECT * FROM hotels WHERE id = ?", (hid,)).fetchone()
        self.assertEqual(row["name"], "Test Hotel")
        conn.close()

    def test_upsert_summary(self):
        conn = scraper.get_db()
        hid  = scraper.make_id("upsert_test")
        conn.execute("INSERT INTO hotels (id, place_id, name) VALUES (?, ?, ?)",
                     (hid, "upsert_test", "Upsert Hotel"))
        for speed in [200.0, 350.0]:
            conn.execute("""
                INSERT OR REPLACE INTO hotel_wifi_summary
                (hotel_id, avg_speed_mbps, wifi_score, use_case_tags, updated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (hid, speed, int(speed / 5), "[]", "2026-01-01"))
        conn.commit()
        row = conn.execute("SELECT avg_speed_mbps FROM hotel_wifi_summary WHERE hotel_id = ?", (hid,)).fetchone()
        self.assertEqual(row["avg_speed_mbps"], 350.0)
        conn.close()


class TestExtraction(unittest.TestCase):

    def _mock_client(self, payload):
        client  = MagicMock()
        message = MagicMock()
        message.content = [MagicMock(text=json.dumps(payload))]
        client.messages.create.return_value = message
        return client

    def test_basic_extraction(self):
        client = self._mock_client(MOCK_EXTRACTION)
        result = scraper.extract_wifi_signals(MOCK_REVIEWS, client)
        self.assertEqual(len(result), 5)
        self.assertEqual(result[0]["speed_mbps"], 450)
        self.assertEqual(result[0]["sentiment"], "excellent")
        self.assertFalse(result[4]["wifi_mentioned"])

    def test_strips_markdown_fences(self):
        wrapped = "```json\n" + json.dumps(MOCK_EXTRACTION) + "\n```"
        client  = self._mock_client(None)
        client.messages.create.return_value.content = [MagicMock(text=wrapped)]
        result  = scraper.extract_wifi_signals(MOCK_REVIEWS, client)
        self.assertEqual(len(result), 5)

    def test_empty_input_skips_api(self):
        client = MagicMock()
        result = scraper.extract_wifi_signals([], client)
        self.assertEqual(result, [])
        client.messages.create.assert_not_called()


if __name__ == "__main__":
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(unittest.TestLoader().loadTestsFromModule(__import__("__main__")))
    exit(0 if result.wasSuccessful() else 1)
