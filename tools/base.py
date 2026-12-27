"""Common tool metadata and structured execution results."""
from dataclasses import dataclass
from typing import Callable, Any

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    input_model: type[BaseModel]
    permission: str
    execute: Callable

    @property
    def parameters(self):
        """JSON Schema suitable for inclusion in a tool definition."""
        return self.input_model.model_json_schema()


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra='forbid')
    code: str
    location: list[str | int] = Field(default_factory=list)
    message: str


class ToolResult(BaseModel):
    model_config = ConfigDict(extra='forbid')
    ok: bool
    data: Any = None
    error: str = ''
    errors: list[ErrorDetail] = Field(default_factory=list)
