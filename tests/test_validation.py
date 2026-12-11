import json
import unittest
from pathlib import Path
from agents.validation import validate_input, InputValidationError, word_count
from agents.offline_demo import make_demo_story
ROOT = Path(__file__).resolve().parents[1]
class ProjectSmokeTests(unittest.TestCase):
    def test_all_ten_public_inputs_validate_and_offline_story_is_nonempty(self):
        files = sorted((ROOT / 'examples' / 'inputs').glob('*.json'))
        self.assertEqual(len(files), 10)
        for path in files:
            data = json.loads(path.read_text(encoding='utf-8'))
            validate_input(data)
            story = make_demo_story(data)
            self.assertGreater(word_count(story), 50, path.name)
            target = data['story_request']['target_word_count']
            self.assertGreaterEqual(word_count(story), int(target * 0.80), path.name)
            self.assertLessEqual(word_count(story), int(target * 1.15), path.name)
    def test_sensitive_child_fields_are_rejected(self):
        data = json.loads((ROOT / 'examples' / 'inputs' / '01_space_adventure.json').read_text(encoding='utf-8'))
        data['child']['phone_number'] = '000'
        with self.assertRaises(InputValidationError):
            validate_input(data)
    def test_sample_outputs_have_exact_contract(self):
        expected = {'story_id', 'title', 'story', 'moral', 'age_range'}
        files = sorted((ROOT / 'examples' / 'outputs').glob('*.json'))
        self.assertGreaterEqual(len(files), 6)
        for path in files:
            data = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(set(data), expected)
            self.assertTrue(data['story'].strip())
if __name__ == '__main__':
    unittest.main()
