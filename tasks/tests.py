from django.test import TestCase
from .scoring import analyze_tasks
from datetime import date

class ScoringTests(TestCase):
    def setUp(self):
        self.today = date(2025, 11, 29)

    def test_overdue_boost(self):
        t = {'id': '1', 'title': 'old', 'due_date': '2025-11-25', 'importance': 5, 'estimated_hours': 2, 'dependencies': []}
        res = analyze_tasks([t], today=self.today)
        self.assertTrue(res['results'][0]['score'] > 50)

    def test_quick_task_bonus(self):
        t = {'id': '2', 'title': 'quick', 'due_date': '2025-12-30', 'importance': 4, 'estimated_hours': 1, 'dependencies': []}
        res = analyze_tasks([t], today=self.today)
        self.assertIn('Quick task', " ".join(res['results'][0]['reasons']))

    def test_circular_dependency_detection(self):
        a = {'id': 'A', 'title': 'A', 'due_date': '2025-12-01', 'importance': 5, 'estimated_hours': 2, 'dependencies': ['B']}
        b = {'id': 'B', 'title': 'B', 'due_date': '2025-12-02', 'importance': 5, 'estimated_hours': 2, 'dependencies': ['A']}
        res = analyze_tasks([a,b], today=self.today)
        self.assertTrue(set(res['circular_ids']) == {'A','B'})
