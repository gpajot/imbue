import pytest

from imbue.dependency import SubDependency
from imbue.utils import (
    get_param_annotations,
    get_return_annotation,
    unwrap_alias,
    unwrap_generic,
)

type StrAlias = str


@pytest.mark.parametrize(
    ("tp", "expected"),
    [
        (str, str),
        (StrAlias, str),
    ],
)
def test_unwrap_alias(tp, expected) -> None:
    assert unwrap_alias(tp) is expected


@pytest.mark.parametrize(
    ("tp", "expected"),
    [
        (str, str),
        (set[str], set),
    ],
)
def test_unwrap_generic(tp, expected) -> None:
    assert unwrap_generic(tp) is expected


def func(a: int, b: str = "b") -> str:
    return f"{a}-{b}"


class A:
    def f(self, a: int, b: str = "b") -> str:
        return f"{a}-{b}"


def test_get_param_annotations() -> None:
    assert tuple(get_param_annotations(func)) == (
        SubDependency("a", int, True),
        SubDependency("b", str, False),
    )


def test_get_param_annotations_method() -> None:
    assert tuple(get_param_annotations(A.f)) == (
        SubDependency("a", int, True),
        SubDependency("b", str, False),
    )


def test_get_return_annotation():
    assert get_return_annotation(func) is str
