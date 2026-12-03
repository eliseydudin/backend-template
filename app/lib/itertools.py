from collections.abc import Callable, Hashable, Iterable
from typing import overload


@overload
def select_by_key[K: Hashable, T](
    collection: Iterable[T],
    keyof: Callable[[T], K],
) -> dict[K, list[T]]: ...


@overload
def select_by_key[K: Hashable, T, V](
    collection: Iterable[T],
    keyof: Callable[[T], K],
    map: Callable[[T], V],
) -> dict[K, list[V]]: ...


def select_by_key[K: Hashable, T, V = T](
    collection: Iterable[T],
    keyof: Callable[[T], K],
    map: Callable[[T], V] | None = None,
):
    values = {}
    for value in collection:
        key = keyof(value)
        if key not in values:
            values[key] = []

        if map:
            values[key].append(map(value))
        else:
            values[key].append(value)

    return values


__all__ = [
    "select_by_key",
]
