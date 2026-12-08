import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import outliers as o  # noqa: E402

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
CFG = dict(o.DEFAULTS)


def ts(hours_ago: float) -> str:
    return (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%S+0000")


def account(views_by_age: list[tuple[float, int]], name="acct") -> o.Account:
    a = o.Account(name)
    for i, (age, v) in enumerate(views_by_age):
        a.reels.append(o.Reel(id=f"{name}{i}", account=name, permalink=f"https://ig/{i}",
                              timestamp=ts(age), views=v, likes=v // 100, comments=v // 1000))
    return a


class ScoringTests(unittest.TestCase):
    def test_multiple_is_views_over_median(self):
        # 12 reels at 4K, one fresh reel at 100K → median 4K, multiple 25×
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(30, 100_000)])
        hits = [x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)]
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].value, 100_000)
        self.assertAlmostEqual(hits[0].multiple, 25.0)
        self.assertFalse(hits[0].low_data)

    def test_bar_requires_min_views(self):
        # 10× but only 20K views → below the 25K bar
        a = account([(24 * (i + 2), 2000) for i in range(12)] + [(30, 20_000)])
        self.assertEqual([x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)], [])

    def test_old_reels_excluded(self):
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(24 * 20, 500_000)])
        self.assertEqual([x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)], [])

    def test_low_data_and_early_flags(self):
        a = account([(24 * 3, 3000), (24 * 4, 3000), (24 * 5, 3000), (5, 90_000)])
        hits = [x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)]
        self.assertTrue(hits[0].low_data)
        self.assertTrue(hits[0].early)

    def test_engagement_fallback_has_no_view_floor(self):
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(30, 40_000)])
        a.metric = "engagement"
        for r in a.reels:
            r.views = None
        hits = [x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)]
        self.assertEqual(len(hits), 1)          # likes+comments 440 vs normal 44 = 10×
        self.assertAlmostEqual(hits[0].multiple, 10.0)

    def test_rank_new_first_then_multiple(self):
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(30, 100_000), (40, 200_000)])
        hits = [x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)]
        hits[1].new = False                      # the 200K one was seen before
        ranked = o.rank(hits)
        self.assertEqual(ranked[0].value, 100_000)

    def test_history_marks_seen_and_gain(self):
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(30, 100_000)])
        hits = [x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)]
        rid = hits[0].reel.id
        prev = {"accounts": [{"reels": [{"id": rid, "account": "acct", "permalink": "",
                                          "timestamp": ts(30), "views": 60_000}]}]}
        o.apply_history(hits, {rid: {}}, prev)
        self.assertFalse(hits[0].new)
        self.assertEqual(hits[0].gained_since_last, 40_000)


class WatchlistTests(unittest.TestCase):
    def test_parses_handles_urls_tags_and_comments(self):
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("# comment\n@One core\nhttps://www.instagram.com/two_2/\nthree.x\n"
                    "youtube.com/@chan\n@one\n\n")
        self.assertEqual(o.read_watchlist(Path(f.name)), ["one", "two_2", "three.x"])

    def test_timestamp_format(self):
        self.assertEqual(o.parse_ts("2026-12-01T14:03:22+0000").utcoffset(), timedelta(0))


class RenderTests(unittest.TestCase):
    def test_render_contains_table_and_accounts(self):
        a = account([(24 * (i + 2), 4000) for i in range(12)] + [(30, 100_000)])
        a.reels[-1].caption = "Coaches: stop doing this | ever\nmore"
        hits = o.rank([x for x in o.score_account(a, CFG, NOW) if o.passes_bar(x, CFG)])
        md = o.render("2026-12-08", hits, [a], CFG)
        self.assertIn("25.0×", md)
        self.assertIn("NEW", md)
        self.assertIn("Coaches: stop doing this / ever", md)
        self.assertIn("| @acct |", md)


if __name__ == "__main__":
    unittest.main()
