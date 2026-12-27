import sqlite3
import unittest
from tools import build_registry
from tools.base import Tool


class ToolTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, kind TEXT, body TEXT, due TEXT DEFAULT '', done INTEGER DEFAULT 0)")
        self.registry = build_registry()

    def run_tool(self, name, **kwargs):
        return self.registry.execute(name, self.db, kwargs)

    def test_registry_and_validation(self):
        self.assertIsNone(self.registry.get('missing'))
        self.assertFalse(self.run_tool('missing').ok)
        self.assertFalse(self.run_tool('create_task', body=3).ok)
        self.assertFalse(self.run_tool('create_task', body='x', extra=1).ok)
        tool = self.registry.get('create_task')
        self.assertEqual(tool.permission, 'write')
        with self.assertRaises(ValueError):
            self.registry.register(tool)
        self.assertFalse(self.run_tool('delete_task', item_id=True).ok)

    def test_items_and_kind_isolation(self):
        task = self.run_tool('create_task', body='Study', due='2027-01-02')
        self.assertTrue(task.ok)
        key = task.data['id']
        self.assertFalse(self.run_tool('delete_note', item_id=key).ok)
        self.assertTrue(self.run_tool('complete_task', item_id=key).ok)
        self.assertEqual(self.run_tool('get_tasks', pending_only=True).data, [])
        self.assertTrue(self.run_tool('delete_task', item_id=key).ok)
        self.assertFalse(self.run_tool('delete_task', item_id=key).ok)
        self.assertTrue(self.run_tool('save_memory', body='Evenings').ok)
        self.assertEqual(len(self.run_tool('search_memory', query='evening').data), 1)
        note = self.run_tool('create_note', body='ML').data
        self.assertTrue(self.run_tool('update_note', item_id=note['id'], body='AI').ok)
        self.assertEqual(len(self.run_tool('search_notes', query='ai').data), 1)

    def test_utilities(self):
        self.assertEqual(self.run_tool('calculator', expression='2500 * 15 / 100').data['result'], 375)
        self.assertFalse(self.run_tool('calculator', expression='__import__("os")').ok)
        self.assertFalse(self.run_tool('calculator', expression='1 / 0').ok)
        self.assertEqual(self.run_tool('calculate_date_difference', start_date='2027-01-01', end_date='2027-01-04').data['days'], 3)
        self.assertTrue(self.run_tool('get_current_datetime').ok)


if __name__ == '__main__':
    unittest.main()
