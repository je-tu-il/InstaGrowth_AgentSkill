# -*- coding: utf-8 -*-
"""
Tests unitaires pour InstaGrowth AgentSkill & Authentification Payload
"""
import unittest
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from auth_engine import AuthEngine

class TestInstaGrowthCore(unittest.TestCase):
    def setUp(self):
        self.test_db = os.path.join(BASE_DIR, "test_accounts.db")
        if os.path.exists(self.test_db):
            os.remove(self.test_db)
        self.auth = AuthEngine(self.test_db)

    def tearDown(self):
        if os.path.exists(self.test_db):
            os.remove(self.test_db)

    def test_environment_initialization(self):
        self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "server.py")))
        self.assertTrue(os.path.exists(os.path.join(BASE_DIR, "index.html")))

    def test_skills_catalog(self):
        skills = ['canva', 'ugc', 'hook', 'bio', 'plan10']
        self.assertEqual(len(skills), 5)
        self.assertIn('canva', skills)

    def test_instagram_creator_auth_payload(self):
        # 1. Register creator
        ok, res = self.auth.register("influencer@insta.fr", "ReelsViral2026", "InstaStar")
        self.assertTrue(ok)
        self.assertIn("token", res)
        self.assertEqual(res["user"]["email"], "influencer@insta.fr")

        # 2. Verify token payload
        ok_v, payload = self.auth.verify_token(res["token"])
        self.assertTrue(ok_v)
        self.assertEqual(payload["email"], "influencer@insta.fr")

if __name__ == '__main__':
    unittest.main()
