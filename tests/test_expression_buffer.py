"""Tests for core/expression_buffer.py (Member 1): the editable token line and its cursor."""
import pytest

from core.exceptions import InvalidInputError
from core.expression_buffer import ExpressionBuffer


@pytest.fixture
def buffer():
    buf = ExpressionBuffer()
    for token in ("sin(", "3", "0", ")"):
        buf.insert(token)
    return buf


def test_new_buffer_is_empty():
    buf = ExpressionBuffer()
    assert buf.is_empty and buf.text == ""


def test_insert_appends_at_the_cursor(buffer):
    assert buffer.text == "sin(30)"
    assert buffer.before_cursor == "sin(30)" and buffer.after_cursor == ""


def test_insert_in_the_middle(buffer):
    buffer.move(-1)
    buffer.insert("5")
    assert buffer.text == "sin(305)"


def test_delete_removes_a_whole_key(buffer):
    buffer.move(-3)                 # cursor right after 'sin('
    buffer.delete()
    assert buffer.text == "30)"


def test_delete_at_the_start_does_nothing(buffer):
    buffer.move(-10)
    buffer.delete()
    assert buffer.text == "sin(30)"


def test_cursor_stays_inside_the_line(buffer):
    buffer.move(-100)
    assert buffer.before_cursor == ""
    buffer.move(+100)
    assert buffer.after_cursor == ""


def test_move_to_end(buffer):
    buffer.move(-2)
    buffer.move_to_end()
    assert buffer.after_cursor == ""


@pytest.mark.parametrize("offset, before", [(0, ""), (2, ""), (3, "sin("), (5, "sin(3"), (99, "sin(30)")])
def test_click_snaps_to_the_nearest_key_boundary(buffer, offset, before):
    # A click inside 'sin(' never splits the key.
    buffer.move_to_offset(offset)
    assert buffer.before_cursor == before


def test_clear(buffer):
    buffer.clear()
    assert buffer.is_empty and buffer.before_cursor == ""


def test_too_many_tokens():
    buf = ExpressionBuffer()
    for _ in range(ExpressionBuffer.MAX_TOKENS):
        buf.insert("1")
    with pytest.raises(InvalidInputError, match="too long"):
        buf.insert("1")
