from pydantic_validation_formatter import customize_validation_message
from pydantic import BaseModel, ValidationError, Field, ConfigDict
import pytest
from typing import Annotated

@pytest.mark.parametrize("input_id, expected_error", [
    (10, "Input should be less than 5"),
    (-1, "Input should be greater than 0"),
    (5, "Input should be less than 5"),
])
def test_validation_error_formatter_with_no_template(input_id, expected_error):
    @customize_validation_message
    class Hero(BaseModel):
        id: int = Field(gt=0, lt=5)
        name: str

    try:
        Hero(id=input_id, name="hero")
    except ValidationError as exc:
        error_messages = [error["msg"] for error in exc.errors()]
        assert error_messages == [expected_error]

@pytest.mark.parametrize("input_id, expected_error", [
    (10, "Input should be less than 5"),
    (-1, "id value should be greater than 0 but received -1"),
])
def test_validation_error_formatter_with_custom_template_pydantic_v2(input_id, expected_error):
    @customize_validation_message
    class Hero(BaseModel):
        id: int = Field(gt=0, lt=5)
        name: str
        model_config = ConfigDict(validation_message_template={
            "id": {
                "greater_than": "id value should be greater than {gt} but received {input}",
            },
        })

    try:
        Hero(id=input_id, name="hero")
    except ValidationError as exc:
        error_messages = [error["msg"] for error in exc.errors()]
        assert error_messages == [expected_error]


def test_validation_error_formatter_with_nested_models_with_no_config_on_root():
    """
    Currently for nested models, need to define model config on root model.
    """
    @customize_validation_message
    class Item(BaseModel):
        id: int = Field(gt=0)
        model_config = ConfigDict(validation_message_template={
            "id": {
                "greater_than": "id value should be greater than {gt} but received {input}",
            },
        })
    
    @customize_validation_message
    class Cart(BaseModel):
        items: Item
    try:
        Cart(items={"id": -1})
    except ValidationError as exc:
        print(exc.errors())
        error_messages = [error["msg"] for error in exc.errors()]
        assert error_messages != ["id value should be greater than 0 but received -1"]

@pytest.mark.parametrize("input_payload, expected_message", [
    (
        dict(items={"id": -1}, ids=[1], nested_items=[[{"id": 1}]]), 
        "FROM ROOT MODEL: id value should be greater than 0 but received -1"
    ),
    (
        dict(items={"id": 1}, ids=[-1], nested_items=[[{"id": 1}]]), 
        "ids value should be greater than 0 but received -1"
    ),
    (
        dict(items={"id": 1}, ids=[1], nested_items=[[{"id": -1}]]), 
        "FROM ROOT MODEL: nested_items id value should be greater than 0 but received -1"
    ),
])
def test_validation_error_formatter_with_nested_models_with_config_on_root(input_payload, expected_message):
    """
    Currently for nested models, need to define model config on root model.
    """
    @customize_validation_message
    class Item(BaseModel):
        id: int = Field(gt=0)
        model_config = ConfigDict(validation_message_template={
            "id": {
                "greater_than": "id value should be greater than {gt} but received {input}",
            },
        })
    
    @customize_validation_message
    class Cart(BaseModel):
        items: Item
        ids: list[Annotated[int, Field(gt=0)]]
        nested_items: list[list[Item]]

        model_config = ConfigDict(validation_message_template={
            "items.id": {"greater_than": "FROM ROOT MODEL: id value should be greater than {gt} but received {input}"},
            "ids": {"greater_than": "ids value should be greater than {gt} but received {input}"},
            "nested_items.*.*.id": {"greater_than": "FROM ROOT MODEL: nested_items id value should be greater than {gt} but received {input}"},
        })
    try:
        Cart(**input_payload)
    except ValidationError as exc:
        print(exc.errors())
        error_messages = [error["msg"] for error in exc.errors()]
        assert error_messages == [expected_message]