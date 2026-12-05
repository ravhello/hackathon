from datetime import timedelta
import unittest

from yournextpurchase import Recommender, benchmark, synthetic_world


class RecommendationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog, cls.baskets, cls.cutoff = synthetic_world()
        cls.train = [basket for basket in cls.baskets if basket.day < cls.cutoff]
        cls.model = Recommender(cls.catalog, cls.train)

    def test_world_is_reproducible(self):
        self.assertEqual((self.catalog, self.baskets, self.cutoff), synthetic_world())
        self.assertEqual(len(self.catalog), 36)
        self.assertEqual(len(self.train), 1080)
        self.assertTrue(all(
            self.model.available(sku, basket.day)
            for basket in self.baskets
            for sku in basket.items
        ))

    def test_unknown_profile_uses_stock_filtered_popularity(self):
        expected = self.model.recommend(None, self.cutoff)
        self.assertEqual(expected, self.model.recommend("Unknown profile", self.cutoff))
        self.assertTrue(all(self.model.available(pick.product.id, self.cutoff) for pick in expected))
        self.assertTrue(all(pick.reason == "Popular with shoppers" for pick in expected))

    def test_cart_uses_co_purchases_and_excludes_selected_items(self):
        picks = self.model.recommend("Running 01", self.cutoff, ("P01",))
        self.assertEqual(picks[0].product.name, "Tempo Socks")
        self.assertEqual(picks[0].reason, "Frequently bought with your basket")
        self.assertNotIn("P01", [pick.product.id for pick in picks])

    def test_stock_change_removes_previous_top_pick(self):
        last_day = self.cutoff + timedelta(days=6)
        self.assertFalse(self.model.available("P02", last_day))
        picks = self.model.recommend("Running 01", last_day, ("P01",))
        self.assertEqual(len(picks), 5)
        self.assertNotIn("P02", [pick.product.id for pick in picks])

    def test_empty_training_set_returns_valid_products(self):
        model = Recommender(self.catalog, [])
        self.assertEqual(len(model.recommend(None, self.cutoff, k=3)), 3)
        self.assertEqual(model.history("Unknown profile"), [])

    def test_benchmark_uses_one_holdout_per_profile_and_seed(self):
        result = benchmark()
        self.assertEqual([run["queries"] for run in result["runs"]], [120, 120, 120])
        self.assertEqual({run["train_end_exclusive"] for run in result["runs"]}, {self.cutoff.isoformat()})
        self.assertGreater(result["mean"]["personalized"]["mrr"], result["mean"]["popularity"]["mrr"])