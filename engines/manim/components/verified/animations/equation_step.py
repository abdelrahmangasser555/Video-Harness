"""
EquationStep — reveal a LaTeX equation with a smooth write-in animation.

Use when stepping through formulas, derivations, or proof lines.

Customizable props:
  - latex (str): LaTeX expression to render
  - color (str): equation color
  - font_size (int): MathTex font size
  - run_time (float): Write animation duration
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Scene, Write

try:
    from manim import MathTex
except ImportError:  # pragma: no cover
    from manim import Text as MathTex  # type: ignore[assignment]

COMPONENT_NAME = "equation_step"
COMPONENT_CATEGORY = "animations"


@dataclass
class EquationStepProps:
    latex: str = r"E = mc^2"
    color: str = "#F8FAFC"
    font_size: int = 48
    run_time: float = 1.0


def build_equation_step(props: EquationStepProps | dict):
    from videoos_manim.props import merge_props

    resolved = merge_props(EquationStepProps, props, None)
    equation = MathTex(resolved.latex, font_size=resolved.font_size, color=resolved.color)
    return equation


def play_equation_step(scene: Scene, equation, *, run_time: float | None = None) -> None:
    duration = run_time if run_time is not None else 1.0
    scene.play(Write(equation), run_time=duration)


PREVIEW_PROPS = EquationStepProps(latex=r"\frac{d}{dx}x^n = nx^{n-1}")


class PreviewScene(Scene):
    def construct(self) -> None:
        equation = build_equation_step(PREVIEW_PROPS)
        play_equation_step(self, equation, run_time=PREVIEW_PROPS.run_time)
        self.wait(0.8)
