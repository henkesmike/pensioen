import unittest
from unittest.mock import patch

from backend import admin_session


class AdminSessionTests(unittest.TestCase):
    def test_expired_and_changed_cookies_are_rejected(self):
        with patch.object(admin_session.time, "time", return_value=100):
            cookie = admin_session.issue_cookie().split(";", 1)[0]
            self.assertTrue(admin_session.authorized(cookie))
            wrong = cookie[:-1] + ("0" if cookie[-1] != "0" else "1")
            self.assertFalse(admin_session.authorized(wrong))
        with patch.object(admin_session.time, "time", return_value=100 + admin_session.LIFETIME):
            self.assertFalse(admin_session.authorized(cookie))
