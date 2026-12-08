"""Split the suite into CI shards with ``pytest --shard I/N``.

A macOS runner is stopped at fifteen minutes and the suite takes about
twenty-one there, so CI runs it as several jobs. The split is round-robin over
the *sorted* node ids, which does two things a split by file cannot: every
shard is within one test of the others in size, and a parametrized corpus
sweep -- one case per archive, consecutive in sorted order -- is dealt across
all the shards instead of landing whole on one. Sorting makes the choice
independent of collection order, so every xdist worker deselects the same
tests, which xdist requires.
"""

from __future__ import annotations

from collections.abc import Sequence


def parse(spec: str) -> tuple[int, int]:
    """Read a shard specification.

    Parameters
    ----------
    spec : str
        ``"I/N"``: run shard ``I`` of ``N``, counting from one.

    Returns
    -------
    tuple[int, int]
        ``(I, N)``.

    Raises
    ------
    ValueError
        If ``spec`` is not two integers with ``1 <= I <= N``.
    """
    parts = spec.split("/")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise ValueError(f"--shard takes I/N, not {spec!r}")
    index, count = (int(part) for part in parts)
    if not 1 <= index <= count:
        raise ValueError(f"--shard {spec}: need 1 <= I <= N")
    return index, count


def select(nodeids: Sequence[str], index: int, count: int) -> list[str]:
    """Return the node ids shard ``index`` of ``count`` runs.

    Parameters
    ----------
    nodeids : Sequence[str]
        Every collected test, in collection order.
    index : int
        Which shard, counting from one.
    count : int
        How many shards there are.

    Returns
    -------
    list[str]
        This shard's tests, still in collection order.
    """
    mine = set(sorted(nodeids)[index - 1 :: count])
    return [nodeid for nodeid in nodeids if nodeid in mine]
