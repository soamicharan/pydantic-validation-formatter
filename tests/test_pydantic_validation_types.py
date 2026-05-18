"""Tests for Pydantic validation error types vs customize_validation_message (see Pydantic validation_errors docs)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Any

import pytest

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
)

from pydantic_validation_formatter import customize_validation_message

def assert_model_validation_message(input_data: Any, model: BaseModel, err_type: str, expected_message: str):
    with pytest.raises(ValidationError):
        model(**input_data)
    
    try:
        model(**input_data)
    except ValidationError as ei:
        item = next(e for e in ei.errors() if e["type"] == err_type)
        assert item["msg"] == expected_message

@pytest.mark.parametrize("input_bytes, err_type, expected_message", [
    (b"test", "bytes_too_long", "My Custom Error b'test' max_length=3"),
    (b"ab", "bytes_too_short", "My Custom Error b'ab' min_length=3"),
    (123, "bytes_type", "My Custom Error 123 error_type=bytes_type"),
    ("aaa", "bytes_invalid_encoding", "My Custom Error aaa encoding=hex"),
])
def test_bytes_validation_error_formatter(input_bytes, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: bytes = Field(max_length=3, min_length=3)
        model_config = ConfigDict(
            val_json_bytes='hex',
            validation_message_template={
                "x": {
                    "bytes_too_long": "My Custom Error {input} max_length={max_length}",
                    "bytes_too_short": "My Custom Error {input} min_length={min_length}",
                    "bytes_type": "My Custom Error {input} error_type={error_type}",
                    "bytes_invalid_encoding": "My Custom Error {input} encoding={encoding}",
                    'missing': 'My Custom Error missing',
                },
            }
        )

    assert_model_validation_message(dict(x=input_bytes) if input_bytes is not None else {}, TestModel, err_type, expected_message)

@pytest.mark.parametrize("input_bool, err_type, expected_message", [
    (None, 'missing', "My Custom Error missing"),
    ("not a bool", "bool_parsing", "My Custom Error not a bool error_type=bool_parsing"),
    ([], "bool_type", "My Custom Error [] error_type=bool_type"),
])
def test_bool_validation_error_formatter(input_bool, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: bool
        model_config = ConfigDict(
            validation_message_template={
                'x': {
                    'bool_parsing': "My Custom Error {input} error_type={error_type}",
                    'bool_type': "My Custom Error {input} error_type={error_type}",
                    'missing': 'My Custom Error missing',
                }
            }
        )
    
    assert_model_validation_message(dict(x=input_bool) if input_bool is not None else {}, TestModel, err_type, expected_message)

@pytest.mark.parametrize("input_date, err_type, expected_message", [
    (None, 'missing', "My Custom Error missing"),
    (True, "date_type", "My Custom Error True error_type=date_type"),
    (date(1900, 1, 1), "greater_than", "My Custom Error 1900-01-01 gt=2000-01-01"),
    (date(2040, 1, 1), "less_than", "My Custom Error 2040-01-01 lt=2030-01-01"),
    (datetime(2020, 1, 1, 12, 0), "date_from_datetime_inexact", f"My Custom Error {datetime(2020, 1, 1, 12, 0)} error_type=date_from_datetime_inexact"),
    ("2001-01-01T25:00:00", "date_from_datetime_parsing", f"My Custom Error 2001-01-01T25:00:00 error_type=date_from_datetime_parsing"),

])
def test_date_validation_error_formatting(input_date, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: date = Field(gt=date(2000, 1, 1), lt=date(2030, 1, 1))
        model_config = ConfigDict(validation_message_template={
            'x': {
                'date_type': 'My Custom Error {input} error_type={error_type}',
                'greater_than': 'My Custom Error {input} gt={gt}',
                'less_than': 'My Custom Error {input} lt={lt}',
                'date_from_datetime_inexact': 'My Custom Error {input} error_type={error_type}',
                'date_from_datetime_parsing': 'My Custom Error {input} error_type={error_type}',
                'missing': 'My Custom Error missing',
            }
        })
    
    assert_model_validation_message(dict(x=input_date) if input_date is not None else {}, TestModel, err_type, expected_message)

@pytest.mark.parametrize("input_datetime, err_type, expected_message", [
    (None, 'missing', "My Custom Error missing"),
    (True, "datetime_type", "My Custom Error True error_type=datetime_type"),
    (datetime(1900, 1, 1, 0, 0), "greater_than", "My Custom Error 1900-01-01 00:00:00 gt=2000-01-01T00:00:00"),
    (datetime(2040, 1, 1, 0, 0), "less_than", "My Custom Error 2040-01-01 00:00:00 lt=2030-01-01T00:00:00"),
    ("2001-01-01T25:00:00", "datetime_from_date_parsing", f"My Custom Error 2001-01-01T25:00:00 error_type=datetime_from_date_parsing"),

])
def test_datetime_validation_error_formatting(input_datetime, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: datetime = Field(gt=datetime(2000, 1, 1, 0, 0, 0), lt=datetime(2030, 1, 1, 0, 0, 0))
        model_config = ConfigDict(validation_message_template={
            'x': {
                'datetime_type': 'My Custom Error {input} error_type={error_type}',
                'greater_than': 'My Custom Error {input} gt={gt}',
                'less_than': 'My Custom Error {input} lt={lt}',
                'datetime_from_date_parsing': 'My Custom Error {input} error_type={error_type}',
                'missing': 'My Custom Error missing',
            }
        })

    assert_model_validation_message(dict(x=input_datetime) if input_datetime is not None else {}, TestModel, err_type, expected_message)


@pytest.mark.parametrize("input_decimal, err_type, expected_message", [
    (None, 'missing', "My Custom Error missing"),
    ({}, "decimal_type", "My Custom Error {} error_type=decimal_type"),
    ('12.34.56', "decimal_parsing", "My Custom Error 12.34.56 error_type=decimal_parsing"),
    ('999.9', "decimal_max_digits", "My Custom Error 999.9 max_digits=3"),
    ('1.24', "decimal_max_places", "My Custom Error 1.24 decimal_places=1"),

])
def test_decimal_validation_error_formatting(input_decimal, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: Decimal = Field(max_digits=3, decimal_places=1)
        model_config = ConfigDict(validation_message_template={
            'x': {
                'decimal_type': 'My Custom Error {input} error_type={error_type}',
                'decimal_parsing': 'My Custom Error {input} error_type={error_type}',
                'decimal_max_digits': 'My Custom Error {input} max_digits={max_digits}',
                'decimal_max_places': 'My Custom Error {input} decimal_places={decimal_places}',
                'missing': 'My Custom Error missing',
            }
        })

    assert_model_validation_message(dict(x=input_decimal) if input_decimal is not None else {}, TestModel, err_type, expected_message)


@pytest.mark.parametrize("input_int, err_type, expected_message", [
    (None, 'missing', "My Custom Error missing"),
    (17.2250738585072011e308, "finite_number", "My Custom Error error_type=finite_number"),
    (15.5, "int_from_float", "My Custom Error 15.5 error_type=int_from_float"),
    ('abc', "int_parsing", "My Custom Error abc error_type=int_parsing"),
    (10, "greater_than_equal", "My Custom Error 10 ge=15"),
    (22, "less_than_equal", "My Custom Error 22 le=20"),

])
def test_int_validation_error_formatting(input_int, err_type, expected_message):
    @customize_validation_message
    class TestModel(BaseModel):
        x: int = Field(ge=15, le=20, max_length=2)
        model_config = ConfigDict(validation_message_template={
            'x': {
                'finite_number': 'My Custom Error error_type={error_type}',
                'int_from_float': 'My Custom Error {input} error_type={error_type}',
                'int_parsing': 'My Custom Error {input} error_type={error_type}',
                'greater_than_equal': 'My Custom Error {input} ge={ge}',
                'less_than_equal': 'My Custom Error {input} le={le}',
                'missing': 'My Custom Error missing',
            }
        })

    assert_model_validation_message(dict(x=input_int) if input_int is not None else {}, TestModel, err_type, expected_message)

