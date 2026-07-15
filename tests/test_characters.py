import pytest

from vestaboard_tester.characters import CHARACTERS, COLUMNS, ROWS, uniform_matrix


def test_sequence_contains_every_physical_state() -> None:
    assert len(CHARACTERS) == 64
    tail_codes = list(range(59, 61)) + list(range(62, 70))
    assert [state.code for state in CHARACTERS if state.code >= 59] == tail_codes


def test_uniform_matrix_fills_every_bit() -> None:
    matrix = uniform_matrix(37)
    assert len(matrix) == ROWS
    assert all(row == [37] * COLUMNS for row in matrix)


def test_uniform_matrix_rejects_gap() -> None:
    with pytest.raises(ValueError, match="Unsupported"):
        uniform_matrix(61)
