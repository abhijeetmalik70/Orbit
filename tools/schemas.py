"""Strict input contracts shared by the registered tools."""
from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator


class InputModel(BaseModel):
    model_config = ConfigDict(strict=True, extra='forbid')


ItemId = Annotated[int, Field(ge=1, le=2**63 - 1)]
Text = Annotated[str, Field(min_length=1, max_length=10000, pattern=r'\S')]
Query = Annotated[str, Field(max_length=10000)]
ISODate = Annotated[str, Field(pattern=r'^\d{4}-\d{2}-\d{2}$', json_schema_extra={'format': 'date'})]
OptionalDue = Annotated[str, Field(pattern=r'^(?:\d{4}-\d{2}-\d{2})?$')]


def check_date(value):
    if value:
        try:
            date.fromisoformat(value)
        except ValueError:
            raise ValueError('Use a valid calendar date in YYYY-MM-DD format.') from None
    return value


class EmptyInput(InputModel):
    pass


class TextInput(InputModel):
    body: Text


class CreateTaskInput(TextInput):
    due: OptionalDue = ''
    _valid_due = field_validator('due')(check_date)


class GetItemsInput(InputModel):
    query: Query = ''
    item_id: ItemId | None = None
    pending_only: bool = False


class SearchItemsInput(GetItemsInput):
    query: Query


class ItemIdInput(InputModel):
    item_id: ItemId


class UpdateTextInput(ItemIdInput, TextInput):
    pass


class UpdateTaskInput(UpdateTextInput):
    due: OptionalDue = ''
    _valid_due = field_validator('due')(check_date)


class CalculatorInput(InputModel):
    expression: Annotated[str, Field(min_length=1, max_length=200, pattern=r'\S')]


class DateDifferenceInput(InputModel):
    start_date: ISODate
    end_date: ISODate
    _valid_dates = field_validator('start_date', 'end_date')(check_date)
