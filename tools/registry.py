"""Central validation and lookup. Permission enforcement belongs to a future caller."""
from pydantic import ValidationError
from .base import ErrorDetail, ToolResult


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, tool):
        if tool.name in self._tools:
            raise ValueError(f'Tool already registered: {tool.name}')
        if tool.permission not in ('read', 'write', 'delete'):
            raise ValueError('Invalid permission level.')
        self._tools[tool.name] = tool

    def list_tools(self):
        return tuple(self._tools.values())

    def get(self, name):
        return self._tools.get(name) if isinstance(name, str) else None

    def json_schemas(self):
        """Return portable tool definitions; permission is separate metadata."""
        return [{'name': tool.name, 'description': tool.description,
                 'parameters': tool.parameters, 'permission': tool.permission}
                for tool in self.list_tools()]

    def validate(self, name, arguments):
        """Validate without invoking a tool or requiring a database."""
        tool = self.get(name)
        if tool is None:
            return ToolResult(ok=False, error='Unknown tool.', errors=[ErrorDetail(code='unknown_tool', message='Unknown tool.')])
        try:
            validated = tool.input_model.model_validate(arguments, strict=True)
        except ValidationError as error:
            details = [ErrorDetail(code=e['type'], location=list(e['loc']), message=e['msg'])
                       for e in error.errors(include_url=False, include_context=False, include_input=False)]
            return ToolResult(ok=False, error='Invalid tool arguments.', errors=details)
        return ToolResult(ok=True, data=validated.model_dump(exclude_unset=True))

    def execute(self, name, db, arguments):
        validation = self.validate(name, arguments)
        if not validation.ok:
            return validation
        tool = self.get(name)
        try:
            return ToolResult(ok=True, data=tool.execute(db, **validation.data))
        except (TypeError, ValueError, ArithmeticError) as error:
            return ToolResult(ok=False, error=str(error), errors=[ErrorDetail(code='execution_error', message=str(error))])
        except Exception:
            return ToolResult(ok=False, error='Tool execution failed.', errors=[ErrorDetail(code='execution_error', message='Tool execution failed.')])


def build_registry():
    from .item_tools import definitions as item_definitions
    from .utility_tools import definitions as utility_definitions
    registry = ToolRegistry()
    for tool in (*item_definitions(), *utility_definitions()):
        registry.register(tool)
    return registry
