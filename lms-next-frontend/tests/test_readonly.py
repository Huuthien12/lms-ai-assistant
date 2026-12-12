"""Read-only smoke tests against the explicitly approved local Moodle test."""
import os
import sys
import unittest
import requests

sys.path.insert(0, r'D:\DeepTuTor-verified\lms-dlu-demo')
os.environ['DEMO_QUICK_LOGIN_ENABLED'] = 'true'
from demo_quick_login import configured_accounts, load_account_token

BASE = 'http://127.0.0.1:3000'
HEADERS = {'Origin': BASE}

class ReadOnlyIntegration(unittest.TestCase):
    def test_real_accounts_and_course_scope(self):
        expected = {'student-a': False, 'student-b': False, 'teacher-l': True}
        accounts = {a.key: a for a in configured_accounts()}
        self.assertTrue(expected.keys() <= accounts.keys())
        for key, can_sync in expected.items():
            with self.subTest(account=key), requests.Session() as session:
                login = session.post(BASE + '/api/login', headers=HEADERS,
                                     json={'token': load_account_token(accounts[key])}, timeout=40)
                self.assertEqual(login.status_code, 200)
                course = next(c for c in login.json()['courses'] if c['course_key'] == 'INT1339')
                self.assertEqual(course['can_sync'], can_sync)
                for path in ('documents', 'overview', 'flashcards', 'progress'):
                    response = session.get(BASE + '/api/backend/learning/courses/INT1339/' + path, timeout=40)
                    self.assertEqual(response.status_code, 200, path)
                denied = session.get(BASE + '/api/backend/learning/courses/CODEX-NOT-ENROLLED/documents', timeout=40)
                self.assertEqual(denied.status_code, 403)
                self.assertEqual(session.post(BASE + '/api/logout', headers=HEADERS, timeout=10).status_code, 200)
                self.assertEqual(session.get(BASE + '/api/backend/auth/me', timeout=10).status_code, 401)

    def test_invalid_token(self):
        r = requests.post(BASE + '/api/login', headers=HEADERS,
                          json={'token': 'invalid-synthetic-token'}, timeout=30)
        self.assertEqual(r.status_code, 401)

    def test_cross_origin_login_rejected(self):
        r = requests.post(BASE + '/api/login', headers={'Origin':'http://example.invalid'},
                          json={'token':'invalid-synthetic-token'}, timeout=10)
        self.assertEqual(r.status_code, 403)

if __name__ == '__main__':
    unittest.main()