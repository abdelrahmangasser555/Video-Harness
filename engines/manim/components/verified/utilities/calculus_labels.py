"""
CalculusLabels — generate LaTeX strings for basic derivative and integral steps.

Pure utility (no animation). Use when building step-by-step calculus scenes.

Functions:
  - power_rule_derivative_latex(base, exponent) -> str
  - definite_integral_latex(expression, a, b) -> str
  - difference_quotient_latex(expression) -> str
"""

from __future__ import annotations

COMPONENT_NAME = "calculus_labels"
COMPONENT_CATEGORY = "utilities"


def power_rule_derivative_latex(variable: str = "x", exponent: int = 2) -> str:
    """Return LaTeX for d/dx of x^n using the power rule."""
    if exponent == 0:
        return rf"\frac{{d}}{{d{variable}}}{variable}^{exponent} = 0"
    coeff = exponent
    new_exp = exponent - 1
    if new_exp == 1:
        rhs = f"{coeff}{variable}"
    elif new_exp == 0:
        rhs = f"{coeff}"
    else:
        rhs = f"{coeff}{variable}^{new_exp}"
    return rf"\frac{{d}}{{d{variable}}}{variable}^{exponent} = {rhs}"


def definite_integral_latex(expression: str, lower: str, upper: str) -> str:
    """Wrap an integrand in definite integral notation."""
    return rf"\int_{{{lower}}}^{{{upper}}} {expression}\, dx"


def difference_quotient_latex(expression: str, variable: str = "x") -> str:
    """Return LaTeX for a simple difference quotient template."""
    return (
        rf"\frac{{f({variable}+h)-f({variable})}}{{h}} "
        rf"\quad \text{{where }} f({variable})={expression}"
    )
