from dataclasses import Field
from typing import Any, ClassVar, Protocol


class DataclassInstance(Protocol):
    """
    Protocol representing an instance of a dataclass.
    Taken from Typeshed
    """

    __dataclass_fields__: ClassVar[dict[str, Field[Any]]]
