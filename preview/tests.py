from django.test import TestCase
from .analyzer import HRISAnalyzer

class AnalyzerTestCase(TestCase):
    def test_analyzer_with_valid_and_cyclic_data(self):
        csv_content = """employee_id,employee_name,email,manager_id,manager_email,department
DIV-1,Root,root@example.com,,,
DIV-2,Manager,mgr@example.com,DIV-1,,
DIV-3,Worker,worker@example.com,DIV-2,,
DIV-4,Cycle 1,c1@example.com,DIV-5,,
DIV-5,Cycle 2,c2@example.com,DIV-4,,
"""
        analyzer = HRISAnalyzer()
        analyzer.analyze(csv_content)
        
        self.assertEqual(analyzer.total_rows, 5)
        self.assertEqual(len(analyzer.accepted_employees), 5)
        self.assertEqual(analyzer.roots, ['DIV-1'])
        self.assertEqual(len(analyzer.errors), 0)
        self.assertCountEqual(analyzer.cyclic_employees, ['DIV-4', 'DIV-5'])
        self.assertEqual(analyzer.managers_counts['DIV-1'], 1)
        self.assertEqual(analyzer.managers_counts['DIV-2'], 1)

    def test_analyzer_report_into_cycle_not_in_cycle(self):
        csv_content = """employee_id,employee_name,email,manager_id,manager_email,department
DIV-A,A,a@example.com,DIV-B,,
DIV-B,B,b@example.com,DIV-C,,
DIV-C,C,c@example.com,DIV-B,,
"""
        analyzer = HRISAnalyzer()
        analyzer.analyze(csv_content)
        
        self.assertCountEqual(analyzer.cyclic_employees, ['DIV-B', 'DIV-C'])
        # A should not be in cycle

    def test_analyzer_duplicate_identity_invalidates_rows(self):
        csv_content = """employee_id,employee_name,email,manager_id,manager_email,department
DIV-1,Alice,alice@example.com,,,
DIV-1,Alice Duplicate,alice2@example.com,,,
DIV-3,Bob,bob@example.com,DIV-1,,
"""
        analyzer = HRISAnalyzer()
        analyzer.analyze(csv_content)
        
        self.assertEqual(analyzer.total_rows, 3)
        # DIV-1 is a duplicate ID, so both DIV-1 rows are invalid.
        # Bob (DIV-3) is valid but his manager (DIV-1) is now missing/invalid.
        self.assertEqual(len(analyzer.accepted_employees), 1) # Only Bob
        
        self.assertTrue(any("Duplicate employee_id" in err['message'] for err in analyzer.errors))
        self.assertTrue(any("Manager ID DIV-1 not found" in err['message'] for err in analyzer.errors))

    def test_analyzer_conflicting_manager(self):
        csv_content = """employee_id,employee_name,email,manager_id,manager_email,department
DIV-1,Root,root@example.com,,,
DIV-2,Root 2,root2@example.com,,,
DIV-3,Worker,worker@example.com,DIV-1,root2@example.com,
"""
        analyzer = HRISAnalyzer()
        analyzer.analyze(csv_content)
        
        # DIV-3 has conflicting manager
        self.assertTrue(any("different employees" in err['message'] for err in analyzer.errors))
        # Worker is accepted but has no manager (not a root either)
        self.assertEqual(len(analyzer.accepted_employees), 3)
        self.assertCountEqual(analyzer.roots, ['DIV-1', 'DIV-2'])
