"""Small local utilities with no model or external service dependencies."""
import ast
import operator
from datetime import date, datetime
from .base import Tool
from .schemas import CalculatorInput, EmptyInput, DateDifferenceInput


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Mod: operator.mod}


def calculator(db, expression):
    if not isinstance(expression, str) or len(expression) > 200:
        raise ValueError('Expression must be at most 200 characters.')
    def evaluate(node, depth=0):
        if depth > 20:
            raise ValueError('Expression is too complex.')
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            value = _OPS[type(node.op)](evaluate(node.left, depth+1), evaluate(node.right, depth+1))
        elif isinstance(node, ast.UnaryOp) and type(node.op) in (ast.UAdd, ast.USub):
            value = evaluate(node.operand, depth+1) * (-1 if isinstance(node.op, ast.USub) else 1)
        else:
            raise ValueError('Unsupported expression.')
        if abs(value) > 10**100:
            raise ValueError('Result is too large.')
        return value
    try:
        return {'result': evaluate(ast.parse(expression, mode='eval').body)}
    except (SyntaxError, RecursionError, OverflowError):
        raise ValueError('Invalid expression.')


def current_datetime(db):
    return {'datetime': datetime.now().astimezone().isoformat()}


def date_difference(db, start_date, end_date):
    return {'days': (date.fromisoformat(end_date) - date.fromisoformat(start_date)).days}



def definitions():
    return [Tool('calculator', 'Evaluate basic arithmetic (+, -, *, /, %).', CalculatorInput, 'read', calculator),
            Tool('get_current_datetime', 'Get the current local date, time and UTC offset.', EmptyInput, 'read', current_datetime),
            Tool('calculate_date_difference', 'Calculate signed days between two ISO dates.', DateDifferenceInput, 'read', date_difference)]
