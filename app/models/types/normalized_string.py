from typing import Annotated, Any

from pydantic import ValidatorFunctionWrapHandler, WrapValidator


def normalize_string(input: Any, func: ValidatorFunctionWrapHandler):
    if isinstance(input, str):
        input = input.strip(" \n\t")
    return func(input)


NormalizedStr = Annotated[str, WrapValidator(normalize_string)]
