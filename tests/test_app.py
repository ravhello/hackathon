from datetime import date
from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"


class ShowcaseAppTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP)).run()
        self.assertFalse(self.app.exception)

    def click(self, label):
        button = next(button for button in self.app.button if button.label == label)
        button.click().run()
        self.assertFalse(self.app.exception)

    def test_cart_reranks_picks_and_removes_unavailable_product(self):
        self.click("Add Pace Road Shoes")
        self.assertTrue(any("Frequently bought with your basket" in entry.value for entry in self.app.markdown))
        self.click("Add Tempo Socks")
        self.app.date_input(key="ynp_stock_date").set_value(date(2025, 2, 28)).run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("Removed 1 out-of-stock item" in entry.value for entry in self.app.warning))
        buttons = {button.label for button in self.app.button}
        self.assertIn("Remove Pace Road Shoes", buttons)
        self.assertNotIn("Remove Tempo Socks", buttons)
        self.assertNotIn("Add Tempo Socks", buttons)

    def test_new_shopper_does_not_inherit_returning_shopper_basket(self):
        self.click("Add Pace Road Shoes")
        self.app.selectbox(key="ynp_shopper").select("New shopper").run()
        self.assertFalse(self.app.exception)
        self.assertTrue(any("Popular with shoppers" in entry.value for entry in self.app.markdown))
        self.assertNotIn("Remove Pace Road Shoes", {button.label for button in self.app.button})
        self.app.selectbox(key="ynp_shopper").select("Running 01").run()
        self.assertFalse(self.app.exception)
        self.assertIn("Remove Pace Road Shoes", {button.label for button in self.app.button})