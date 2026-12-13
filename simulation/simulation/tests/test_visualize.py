from __future__ import annotations

from pathlib import Path

from stratatwin_sim.config import SimulationConfig
from stratatwin_sim.visualize import (
    save_geometry_figure,
    save_mode_shape_figure,
    save_response_figure,
)


def test_visual_outputs_are_written(fast_config: SimulationConfig, tmp_path: Path) -> None:
    figures = [
        (save_geometry_figure, "bridge-geometry.png"),
        (save_mode_shape_figure, "mode-shapes.png"),
        (save_response_figure, "response-comparison.png"),
    ]
    for render, name in figures:
        path = render(fast_config, tmp_path / name)
        assert path.is_file()
        assert path.stat().st_size > 5_000
