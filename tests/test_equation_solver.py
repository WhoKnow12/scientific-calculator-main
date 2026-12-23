"""Tests for core/equation_solver.py (Member 3): Cramer's rule and equation formatting."""
import pytest

from core.equation_solver import EquationSolver, LinearEquation
from core.exceptions import NoUniqueSolutionError


@pytest.fixture
def solver():
    return EquationSolver()


@pytest.mark.parametrize("eq1, eq2, expected", [
    ((2, 1, 5), (1, -1, 1), (2, 1)),
    ((1, 1, 10), (1, -1, 2), (6, 4)),
    ((0.5, 0, 1), (0, 4, 2), (2, 0.5)),
    ((3, 2, 0), (1, -1, 0), (0, 0)),
])
def test_solve(solver, eq1, eq2, expected):
    x, y = solver.solve(LinearEquation(*eq1), LinearEquation(*eq2))
    assert (x, y) == pytest.approx(expected)


def test_solution_satisfies_both_equations(solver):
    e1, e2 = LinearEquation(3.7, -1.2, 4.4), LinearEquation(-0.6, 2.5, 1.1)
    x, y = solver.solve(e1, e2)
    for e in (e1, e2):
        assert e.a * x + e.b * y == pytest.approx(e.c)


@pytest.mark.parametrize("eq1, eq2", [
    ((1, 2, 3), (2, 4, 7)),      # parallel lines
    ((1, 2, 3), (2, 4, 6)),      # the same line
    ((0, 0, 0), (0, 0, 0)),
])
def test_no_unique_solution(solver, eq1, eq2):
    with pytest.raises(NoUniqueSolutionError):
        solver.solve(LinearEquation(*eq1), LinearEquation(*eq2))


@pytest.mark.parametrize("coefs, text", [
    ((2, 1, 5), "2x + y = 5"),
    ((1, -1, 1), "x - y = 1"),
    ((-1, 0, 3), "-x = 3"),
    ((0, -2, 4), "-2y = 4"),
    ((0, 0, 0), "0 = 0"),
    ((1.5, -1, -2), "1.5x - y = -2"),
])
def test_equation_text(coefs, text):
    assert str(LinearEquation(*coefs)) == text
