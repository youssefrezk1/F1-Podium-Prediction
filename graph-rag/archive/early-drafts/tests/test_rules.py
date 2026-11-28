"""Development checks only; not held-out evaluation measurements."""
import unittest
import json
from pathlib import Path
from acl_ms3.understanding.rules import CATALOG, LABELS, classify

class RuleChecks(unittest.TestCase):
    def test_reserved_evaluation_structure(self):
        path=Path(__file__).resolve().parents[1] / 'evaluation/intent_questions.json'
        cases=json.loads(path.read_text())['items']
        self.assertGreaterEqual(len(cases),50)
        questions={case['question'] for case in cases}
        self.assertEqual(len(questions),len(cases))
        development={q for family in CATALOG for q in family['examples']}
        self.assertFalse(questions & development)
        for family in CATALOG:
            group=[case for case in cases if case['expected_intent']==family['label']]
            self.assertGreaterEqual(len(group),4)
            self.assertTrue(all(case['expected_operation'] in {op['name'] for op in family['operations']}
                                for case in group))

    def test_contract(self):
        self.assertEqual(len(CATALOG), 10)
        self.assertEqual(len(LABELS), 10)
        for item in CATALOG:
            self.assertGreaterEqual(len(item['examples']), 4)
            names = [op['name'] for op in item['operations']]
            self.assertEqual(len(names), len(set(names)))
            if item['route'] == 'graph':
                self.assertEqual(len(names), 4)
                self.assertTrue(all(op['nodes'] for op in item['operations']))

    def test_development_operations(self):
        for item in CATALOG:
            for operation in item['operations']:
                for question in operation['examples']:
                    with self.subTest(question=question):
                        result = classify(question)
                        self.assertEqual(result.status, 'classified')
                        self.assertEqual(result.intent, item['label'])
                        self.assertEqual(result.operation, operation['name'])

    def test_missing_entities(self):
        result=classify('How many podiums did Leclerc get?')
        self.assertEqual((result.intent,result.operation),('driver_performance','season_podiums'))

    def test_uncertainty_and_multiple_operations(self):
        for question in ('', 'Tell me about racing', 'How many poles and podiums did Leclerc get in 2022?',
                         "What is Hamilton's code and when was he born?",
                         'Give me a recipe and predict Norris at Miami.'):
            with self.subTest(question=question):
                self.assertEqual(classify(question).status,'clarify')

    def test_follow_up_and_operation_change(self):
        for question in ('And in 2023?', 'What about Norris?', '2021?'):
            result=classify(question,'driver_performance','season_podiums')
            self.assertEqual(result.status,'follow_up')
            self.assertEqual(result.operation,'season_podiums')
        self.assertEqual(classify('2021?').status,'clarify')
        result=classify('How many points did he score in 2019?','driver_performance','season_podiums')
        self.assertEqual(result.operation,'season_points')
        self.assertEqual(classify('What about the weather?','driver_performance').intent,'out_of_scope')

    def test_invalid_input(self):
        with self.assertRaises(TypeError): classify(None)
        with self.assertRaises(ValueError): classify('2021?','not_a_label')
        with self.assertRaises(ValueError): classify('2021?','driver_profiles','season_points')

if __name__ == '__main__': unittest.main()
