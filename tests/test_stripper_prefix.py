from __future__ import annotations

from collections.abc import Sequence
from typing import overload

import pytest

from jaraco.text import SeparatedValues, Stripper, WordSet


class _GuardedSeq(Sequence[str]):
    """Sequence wrapper rejecting negative slice stops (guards infinite loops)."""

    def __init__(self, items: tuple[str, ...]) -> None:
        self._items = items

    def __len__(self) -> int:
        return len(self._items)

    @overload
    def __getitem__(self, index: int) -> str: ...
    @overload
    def __getitem__(self, index: slice) -> _GuardedSeq: ...
    def __getitem__(self, index: int | slice) -> str | _GuardedSeq:
        if isinstance(index, slice):
            assert index.stop is None or index.stop >= 0, (
                f'negative slice stop {index.stop}'
            )
            return _GuardedSeq(self._items[index])
        return self._items[index]


@pytest.mark.parametrize(
    ('prefix', 'lines', 'expected'),
    [
        (
            'abc',
            ['abcdef\n', 'xyz\n', '123abc456\n'],
            ['def\n', 'xyz\n', '123abc456\n'],
        ),
        ('abc', ['abcabc', 'abc', ''], ['abc', '', '']),
        ('abc', ['ab'], ['ab']),
        ('foo', ['bar', 'barfoo', 'foobar'], ['bar', 'barfoo', 'bar']),
        (
            'café:',
            ['café:latte', 'latte:café:', 'tea'],
            ['latte', 'latte:café:', 'tea'],
        ),
        ('', ['abc', 'xyz'], ['abc', 'xyz']),
        (None, ['abc', 'xyz'], ['abc', 'xyz']),
    ],
)
def test_stripper_only_removes_leading_prefix(
    prefix: str | None,
    lines: list[str],
    expected: list[str],
) -> None:
    stripper = Stripper(prefix, lines)
    assert list(stripper.lines) == expected


def test_stripper_reassigned_prefix_preserves_nonmatching_lines() -> None:
    res = Stripper.strip_prefix(['abcdef\n', 'abc\n'])
    assert res.prefix == 'abc'
    res.prefix = 'bc'
    assert list(res.lines) == ['abcdef\n', 'abc\n']

    res2 = Stripper.strip_prefix(['abcdef\n', 'abc\n'])
    res2.prefix = 'xyz'
    assert list(res2.lines) == ['abcdef\n', 'abc\n']


def test_common_prefix_heterogeneous_sequences() -> None:
    guarded = _GuardedSeq(('a', 'b'))
    assert list(Stripper.common_prefix(guarded, ['a', 'c'])) == ['a']
    assert list(Stripper.common_prefix(guarded, ['x', 'y'])) == []
    assert Stripper.common_prefix(['a', 'b'], ('a', 'c')) == ['a']
    assert Stripper.common_prefix(('a', 'b'), ['a', 'c']) == ('a',)
    assert Stripper.common_prefix([], ()) == []
    assert Stripper.common_prefix(WordSet(('a', 'b')), ['a', 'c']) == WordSet(('a',))
    assert Stripper.common_prefix('ab', ['a', 'c']) == 'a'
    assert Stripper.common_prefix(['a', 'b', 'x'], 'abc') == ['a', 'b']


def test_common_prefix_separated_values() -> None:
    assert (
        Stripper.common_prefix(SeparatedValues('hello'), SeparatedValues('hello'))
        == 'hello'
    )
    assert (
        Stripper.common_prefix(SeparatedValues('abc,def'), SeparatedValues('abc,xyz'))
        == 'abc,'
    )
    assert (
        Stripper.common_prefix(SeparatedValues('   a,b'), SeparatedValues('a,c')) == ''
    )
    assert Stripper.common_prefix(SeparatedValues('foo'), 'foo') == 'foo'
    assert Stripper.common_prefix('foo', SeparatedValues('foo')) == 'foo'

    stripped = Stripper.strip_prefix([
        SeparatedValues('abc,def'),
        SeparatedValues('abc,xyz'),
    ])
    assert stripped.prefix == 'abc,'
    assert list(stripped.lines) == ['def', 'xyz']

    stripped_ws = Stripper.strip_prefix([
        SeparatedValues('   a,b'),
        SeparatedValues('a,c'),
    ])
    assert stripped_ws.prefix == ''
    assert list(stripped_ws.lines) == ['   a,b', 'a,c']


@pytest.mark.parametrize(
    ('s1', 's2', 'expected'),
    [
        ('abcdef', 'abc', 'abc'),
        ('abc', 'abcdef', 'abc'),
        ('abc', 'abc', 'abc'),
        ('abc', 'xyz', ''),
        ('', 'abc', ''),
        ('abc', '', ''),
        ('', '', ''),
    ],
)
def test_common_prefix_strings(s1: str, s2: str, expected: str) -> None:
    assert Stripper.common_prefix(s1, s2) == expected
