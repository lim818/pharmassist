import unittest

from app import app


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_and_knowledge_base_endpoints(self):
        self.assertEqual(self.client.get('/').status_code, 200)

        symptoms = self.client.get('/api/symptoms')
        self.assertEqual(symptoms.status_code, 200)
        self.assertTrue(any(symptoms.get_json().values()))

        statistics = self.client.get('/api/statistics')
        self.assertEqual(statistics.status_code, 200)
        self.assertGreater(statistics.get_json()['total_conditions'], 0)

    def test_report_export_uses_the_current_session(self):
        self.assertEqual(self.client.get('/api/export').status_code, 404)

        response = self.client.post('/api/diagnose', json={
            'age': 30,
            'gender': 'other',
            'symptoms': ['synthetic test input'],
        })
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()['success'])

        exported = self.client.get('/api/export')
        self.assertEqual(exported.status_code, 200)
        self.assertIn('exported_at', exported.get_json())
        self.assertEqual(app.test_client().get('/api/export').status_code, 404)
