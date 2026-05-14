import unittest

import sys

import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from werkzeug.security import generate_password_hash, check_password_hash

import chatbot


class TestPasswordHashing(unittest.TestCase):

    def test_password_hashing(self):

        hashed = generate_password_hash("mypassword")

        self.assertTrue(check_password_hash(hashed, "mypassword"))

        self.assertFalse(check_password_hash(hashed, "wrongpassword"))


class TestEscalationToken(unittest.TestCase):

    def test_strip_when_present(self):

        text, offer = chatbot.strip_escalation_token("I cannot help with that.\n[OFFER_ESCALATION]")

        self.assertEqual(text, "I cannot help with that.")

        self.assertTrue(offer)

    def test_no_strip_when_absent(self):

        text, offer = chatbot.strip_escalation_token("Here is your answer.")

        self.assertEqual(text, "Here is your answer.")

        self.assertFalse(offer)


class TestKBAddAndSearch(unittest.TestCase):

    def test_add_and_search(self):

        import kb

        kb.add_entry("Our return policy allows returns within 30 days of purchase.")

        results = kb.search("Can I return a product?", k=1)

        self.assertTrue(len(results) > 0)

        self.assertIn("return", results[0].lower())


if __name__ == "__main__":

    unittest.main()
