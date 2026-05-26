import os

import sys

import tempfile

import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import db

import auth


class TestAuthLogin(unittest.TestCase):

    def setUp(self):

        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)

        self.tmp.close()

        db.DB_PATH = self.tmp.name

        db.init_db()

        auth.signup("alice", "secret123", role="customer")

    def tearDown(self):

        os.unlink(self.tmp.name)

    def test_login_correct_password(self):

        user = auth.login("alice", "secret123")

        self.assertIsNotNone(user)

        self.assertEqual(user["username"], "alice")

        self.assertEqual(user["role"], "customer")

    def test_login_wrong_password(self):

        self.assertIsNone(auth.login("alice", "wrongpass"))

    def test_login_unknown_user(self):

        self.assertIsNone(auth.login("nobody", "secret123"))


class TestBuildPrompt(unittest.TestCase):

    def test_prompt_includes_escalation_and_kb(self):

        import chatbot

        recent = [

            {"sender": "customer", "content": "hi"},

            {"sender": "bot", "content": "hello"},

        ]

        messages = chatbot.build_prompt("You are helpful.", ["Returns within 30 days."], recent, "what is the return policy?")

        self.assertEqual(messages[0]["role"], "system")

        self.assertIn("[OFFER_ESCALATION]", messages[0]["content"])

        self.assertIn("Returns within 30 days.", messages[0]["content"])

        self.assertEqual(messages[1]["role"], "user")

        self.assertEqual(messages[2]["role"], "assistant")

        self.assertEqual(messages[-1]["role"], "user")

        self.assertEqual(messages[-1]["content"], "what is the return policy?")


class TestEscalationToken(unittest.TestCase):

    def test_strip_when_present(self):

        import chatbot

        text, offer = chatbot.strip_escalation_token("I cannot help with that.\n[OFFER_ESCALATION]")

        self.assertEqual(text, "I cannot help with that.")

        self.assertTrue(offer)

    def test_no_strip_when_absent(self):

        import chatbot

        text, offer = chatbot.strip_escalation_token("Here is your answer.")

        self.assertEqual(text, "Here is your answer.")

        self.assertFalse(offer)


class TestKnowledgeBase(unittest.TestCase):

    def test_add_and_search(self):

        import kb

        kb.add_entry("Our return policy allows returns within 30 days of purchase.")

        results = kb.search("Can I return a product?", k=1)

        self.assertTrue(len(results) > 0)

        self.assertIn("return", results[0].lower())


if __name__ == "__main__":

    unittest.main()
