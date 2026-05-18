import logging
from functools import wraps
from typing import Type

from pydantic import BaseModel, ValidationError
from pydantic_core import InitErrorDetails, PydanticCustomError

logger = logging.getLogger(__name__)

def validation_error_formatter(instance: Type[BaseModel], exc: ValidationError) -> ValidationError:
    line_errors = []
    for exc_item in exc.errors():
        loc = exc_item.get("loc") or ()
        # Match templates on the top-level field name (first path segment).
        field = '.'.join(map(
            lambda attr: '*' if isinstance(attr, int) else attr, 
            loc
        )) if loc else ""
        field = field.rstrip('.*')
        validation_message_template = {}

        # Pydantic V2 model_config based config support
        if hasattr(instance, "model_config"):
            validation_message_template = instance.model_config.get("validation_message_template", {})

        # Pydantic V1 Config class based config support
        elif hasattr(instance, "Config"):
            validation_message_template = getattr(instance.Config, "validation_message_template", {})

        msg = validation_message_template.get(field, {}).get(exc_item["type"])
        if msg is not None:
            try:
                formatted_msg = msg.format(
                    error_type=exc_item["type"],
                    field=field,
                    input=exc_item.get("input", ""),
                    **(exc_item.get("ctx") or {}),
                )
                exc_item["type"] = PydanticCustomError(
                    exc_item["type"], formatted_msg, exc_item.get("ctx") or {}
                )
            except KeyError as err:
                missing_key = err.args[0] if err.args else None
                logger.warning(
                    "Skipping custom validation message: template references missing format key "
                    "%r (field=%r, error_type=%r, template=%r).",
                    missing_key,
                    field,
                    exc_item["type"],
                    msg,
                )

        line_errors.append(InitErrorDetails(**exc_item))

    return ValidationError.from_exception_data(title=exc.title, line_errors=line_errors)


def customize_validation_message(pydantic_model: Type[BaseModel]):
    def decorate(init_func):
        @wraps(init_func)
        def wrapper(self: BaseModel, *args, **kwargs):
            try:
                return init_func(self, *args, **kwargs)
            except ValidationError as exc:
                raise validation_error_formatter(instance=self, exc=exc) from None

        return wrapper

    _orig_model_validate = pydantic_model.model_validate.__func__
    _orig_model_validate_json = pydantic_model.model_validate_json.__func__
    
    @classmethod
    def _model_validation_wrapper(cls, *args, **kwargs):
        try:
            return _orig_model_validate(cls, *args, **kwargs)
        except ValidationError as exc:
            raise validation_error_formatter(instance=cls, exc=exc) from None

    

    @classmethod
    def _model_json_validation_wrapper(cls, *args, **kwargs):
        try:
            return _orig_model_validate_json(cls, *args, **kwargs)
        except ValidationError as exc:
            raise validation_error_formatter(instance=cls, exc=exc) from None

    pydantic_model.__init__ = decorate(pydantic_model.__init__)
    pydantic_model.model_validate = _model_validation_wrapper
    pydantic_model.model_validate_json = _model_json_validation_wrapper
    return pydantic_model


__all__ = ["customize_validation_message", "validation_error_formatter"]
