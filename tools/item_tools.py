"""Tools operating on the existing items table; callers own transactions."""
from datetime import date
from .base import Tool
from .schemas import (CreateTaskInput, TextInput, GetItemsInput, SearchItemsInput,
                      UpdateTaskInput, UpdateTextInput, ItemIdInput)


def _text(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 10000:
        raise ValueError('Text must contain 1 to 10000 characters.')
    return value.strip()


def _id(value):
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise ValueError('Invalid item ID.')
    return value


def _due(value):
    if not isinstance(value, str):
        raise ValueError('Due date must be an ISO date or empty.')
    return date.fromisoformat(value).isoformat() if value else ''


def _create(kind):
    def create(db, body, due=''):
        body = _text(body)
        if kind != 'task' and due:
            raise ValueError('Only tasks have due dates.')
        due = _due(due)
        cur = db.execute('INSERT INTO items(kind, body, due) VALUES (?, ?, ?)', (kind, body, due))
        return {'id': cur.lastrowid, 'kind': kind, 'body': body, 'due': due, 'done': 0}
    return create


def _get(kind):
    def get(db, query='', item_id=None, pending_only=False):
        if not isinstance(query, str) or type(pending_only) is not bool:
            raise ValueError('Invalid search options.')
        if item_id is not None:
            _id(item_id)
        rows = db.execute('SELECT id, kind, body, due, done FROM items WHERE kind=? ORDER BY id DESC', (kind,))
        return [dict(zip(('id', 'kind', 'body', 'due', 'done'), row)) for row in rows
                if (item_id is None or row[0] == item_id)
                and (not pending_only or not row[4]) and query.casefold() in row[2].casefold()]
    return get


def _update(kind):
    def update(db, item_id, body, due=None):
        item_id, body = _id(item_id), _text(body)
        if due is None:
            existing = db.execute('SELECT due FROM items WHERE id=? AND kind=?', (item_id, kind)).fetchone()
            if existing is None:
                raise ValueError('Item not found.')
            due = existing[0]
        if kind != 'task' and due:
            raise ValueError('Only tasks have due dates.')
        due = _due(due)
        cur = db.execute('UPDATE items SET body=?, due=? WHERE id=? AND kind=?', (body, due, item_id, kind))
        if not cur.rowcount:
            raise ValueError('Item not found.')
        return {'id': item_id, 'body': body, 'due': due}
    return update


def _delete(kind):
    def delete(db, item_id):
        cur = db.execute('DELETE FROM items WHERE id=? AND kind=?', (_id(item_id), kind))
        if not cur.rowcount:
            raise ValueError('Item not found.')
        return {'id': item_id, 'deleted': True}
    return delete


def complete(db, item_id):
    cur = db.execute("UPDATE items SET done=1 WHERE id=? AND kind='task'", (_id(item_id),))
    if not cur.rowcount:
        raise ValueError('Task not found.')
    return {'id': item_id, 'done': True}



def definitions():
    tools = []
    for kind, names in [('task', ('create_task', 'get_tasks', 'update_task', 'delete_task')),
                        ('memory', ('save_memory', 'retrieve_memory', None, 'delete_memory')),
                        ('note', ('create_note', 'get_notes', 'update_note', 'delete_note'))]:
        create_model = CreateTaskInput if kind == 'task' else TextInput
        update_model = UpdateTaskInput if kind == 'task' else UpdateTextInput
        tools.append(Tool(names[0], f'Create a {kind}.', create_model, 'write', _create(kind)))
        tools.append(Tool(names[1], f'Retrieve saved {kind} items.', GetItemsInput, 'read', _get(kind)))
        if names[2]:
            tools.append(Tool(names[2], f'Update a {kind}.', update_model, 'write', _update(kind)))
        tools.append(Tool(names[3], f'Delete a {kind} by ID.', ItemIdInput, 'delete', _delete(kind)))
    for kind in ('memory', 'note'):
        tools.append(Tool('search_' + ('memory' if kind == 'memory' else 'notes'), f'Search {kind} items.',
                          SearchItemsInput, 'read', _get(kind)))
    tools.append(Tool('complete_task', 'Mark a task complete.', ItemIdInput, 'write', complete))
    return tools
