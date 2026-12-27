import json
import sqlite3
import unittest
from dataclasses import replace
from unittest.mock import Mock

from tools import build_registry
from tools.registry import ToolRegistry


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, kind TEXT, body TEXT, due TEXT DEFAULT '', done INTEGER DEFAULT 0)")
        self.registry = build_registry()

    def test_valid_inputs_and_update_preserves_due(self):
        result = self.registry.execute('create_task', self.db, {'body': 'Study', 'due': '2027-01-02'})
        self.assertTrue(result.ok)
        result = self.registry.execute('update_task', self.db, {'item_id': result.data['id'], 'body': 'Study more'})
        self.assertEqual(result.data['due'], '2027-01-02')
        self.assertTrue(self.registry.execute('create_task', self.db, {'body': 'x', 'due': ''}).ok)

    def test_invalid_inputs_never_call_tool_or_change_database(self):
        original = self.registry.get('create_task')
        spy = Mock(wraps=original.execute)
        registry = ToolRegistry()
        registry.register(replace(original, execute=spy))
        cases = [({}, 'missing', 'body'), ({'body': 123}, 'string_type', 'body'),
                 ({'body': ''}, 'string_too_short', 'body'), ({'body': '   '}, 'string_pattern_mismatch', 'body'),
                 ({'body': 'x', 'unexpected': True}, 'extra_forbidden', 'unexpected'),
                 ({'body': 'x', 'priority': 'urgent'}, 'extra_forbidden', 'priority'),
                 ({'body': 'x', 'due': '2027-02-30'}, 'value_error', 'due'),
                 ({'body': 'x', 'due': 'tomorrow'}, 'string_pattern_mismatch', 'due'),
                 ({'body': 'x' * 10001}, 'string_too_long', 'body')]
        for arguments, code, location in cases:
            with self.subTest(arguments=arguments):
                result = registry.execute('create_task', self.db, arguments)
                self.assertFalse(result.ok)
                self.assertEqual(result.errors[0].code, code)
                self.assertEqual(result.errors[0].location, [location])
                self.assertEqual(self.db.execute('SELECT count(*) FROM items').fetchone()[0], 0)
        spy.assert_not_called()

    def test_ids_dates_types_and_unknown_tool(self):
        for value in (0, -1, 2**63, True, '1', 1.0):
            with self.subTest(value=value):
                self.assertFalse(self.registry.execute('delete_task', self.db, {'item_id': value}).ok)
        for day in ('2027-02-30', '20270101', '2027-1-01', ''):
            self.assertFalse(self.registry.execute('calculate_date_difference', self.db,
                             {'start_date': day, 'end_date': '2027-01-01'}).ok)
        self.assertEqual(self.registry.execute('no_such_tool', self.db, {}).errors[0].code, 'unknown_tool')
        self.assertFalse(self.registry.execute('get_tasks', self.db, []).ok)
        self.assertFalse(self.registry.execute('get_tasks', self.db, {'pending_only': 1}).ok)

    def test_json_schemas_cover_all_tools(self):
        definitions = self.registry.json_schemas()
        self.assertEqual(len(definitions), len(self.registry.list_tools()))
        json.dumps(definitions)
        for definition in definitions:
            self.assertFalse(definition['parameters']['additionalProperties'])
            self.assertIn(definition['permission'], ('read', 'write', 'delete'))
        task = next(item for item in definitions if item['name'] == 'create_task')
        self.assertIn('body', task['parameters']['required'])
        self.assertEqual(task['parameters']['properties']['body']['maxLength'], 10000)
        self.assertEqual(self.registry.get('delete_task').permission, 'delete')


if __name__ == '__main__':
    unittest.main()
