"""Visual output for the Phase 1A virtual bridge simulation.

The simulation is a mathematical model, but it is much easier to understand when
you can see it.  This module renders:

* a side elevation of the truss bridge with its healthy and damaged elements,
* the first mode shape of the healthy and changed-stiffness models,
* the simulated accelerometer waveform and its spectrum,
* an animated (slow-motion) comparison of the two bridges oscillating.

All figures are clearly labelled as synthetic reduced-order simulation output.
"""

from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Polygon

from .bridge_model import BridgeModel, build_bridge_model
from .config import DEFAULT_DAMAGE_TYPE, DEFAULT_LOAD_CASE, SimulationConfig
from .features import calculate_fft
from .response import simulate_trial
from .scenarios import build_scenario_model

# -- palette -----------------------------------------------------------------
BACKGROUND = "#0b1220"
PANEL = "#111c2e"
TEXT = "#e2e8f0"
MUTED = "#94a3b8"
GRID = "#1e293b"
HEALTHY = "#22c55e"
CHANGED = "#f97316"
DAMAGED = "#ef4444"
ACCENT = "#38bdf8"
DECK = "#64748b"

DISCLAIMER = (
    "Synthetic reduced-order simulation — not a physical measurement "
    "and not a validated finite-element model."
)


def _style_axis(
    ax: plt.Axes,
    title: str,
    subtitle: str | None = None,
    *,
    title_loc: str = "left",
    subtitle_loc: str = "left",
) -> None:
    ax.set_facecolor(PANEL)
    ax.set_title(
        title,
        color=TEXT,
        fontsize=12,
        fontweight="bold",
        loc=title_loc,
        pad=12,
    )
    if subtitle:
        x = 0.5 if subtitle_loc == "center" else 0.0
        ax.text(
            x,
            1.02,
            subtitle,
            transform=ax.transAxes,
            color=MUTED,
            fontsize=8.5,
            va="bottom",
            ha="center" if subtitle_loc == "center" else "left",
        )
    for spine in ax.spines.values():
        spine.set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.grid(True, color=GRID, linewidth=0.6, alpha=0.7)
    ax.set_axisbelow(True)


def _normalised_shape(model: BridgeModel, mode: int) -> np.ndarray:
    shape = model.vertical_mode_shape(mode)
    peak = float(np.max(np.abs(shape)))
    if peak <= 0:
        return shape
    return shape / peak


def _draw_truss(
    ax: plt.Axes,
    model: BridgeModel,
    span_m: float,
    shape: np.ndarray,
    amplitude_m: float,
    *,
    damaged_elements: set[int] | None = None,
    line_color: str = ACCENT,
) -> None:
    """Draw a Warren-style truss side elevation with an exaggerated deflection."""

    n_bays = model.n_bays
    x = np.linspace(0.0, span_m, model.n_nodes)
    deck_y = shape * amplitude_m
    height = 0.24 * span_m
    top_y = height + 0.30 * deck_y

    # Truss members: top chord, diagonals, verticals.
    ax.plot(x, top_y, color=line_color, linewidth=2.0, alpha=0.9, zorder=3)
    for i in range(n_bays):
        ax.plot([x[i], x[i]], [deck_y[i], top_y[i]], color=line_color, linewidth=1.0, alpha=0.45, zorder=2)
        ax.plot([x[i], x[i + 1]], [top_y[i], deck_y[i + 1]], color=line_color, linewidth=1.0, alpha=0.55, zorder=2)
        ax.plot([x[i + 1], x[i + 1]], [top_y[i + 1], deck_y[i + 1]], color=line_color, linewidth=1.0, alpha=0.45, zorder=2)

    # Deck (bridge elements), highlighted red where stiffness is reduced.
    damaged = damaged_elements or set()
    for i in range(n_bays):
        is_damaged = i in damaged
        ax.plot(
            [x[i], x[i + 1]],
            [deck_y[i], deck_y[i + 1]],
            color=DAMAGED if is_damaged else DECK,
            linewidth=5.0 if is_damaged else 3.5,
            solid_capstyle="round",
            zorder=4,
        )
        if is_damaged:
            mid_x = 0.5 * (x[i] + x[i + 1])
            mid_y = 0.5 * (deck_y[i] + deck_y[i + 1])
            ax.scatter([mid_x], [mid_y], s=46, color=DAMAGED, zorder=5, edgecolors=BACKGROUND, linewidths=0.8)

    # Supports.
    for support_x in (x[0], x[-1]):
        tri = Polygon(
            [
                [support_x - 0.028 * span_m, -0.075 * span_m],
                [support_x + 0.028 * span_m, -0.075 * span_m],
                [support_x, -0.008 * span_m],
            ],
            closed=True,
            facecolor="#1f2b3d",
            edgecolor=MUTED,
            linewidth=1.0,
            zorder=4,
        )
        ax.add_patch(tri)
        ax.plot([support_x - 0.04 * span_m, support_x + 0.04 * span_m], [-0.075 * span_m] * 2, color=MUTED, linewidth=1.2, zorder=4)

    ax.set_xlim(-0.06 * span_m, 1.06 * span_m)
    ax.set_ylim(-0.11 * span_m, 0.33 * span_m)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("span (m)", color=MUTED, fontsize=8)
    ax.set_yticks([])


def save_geometry_figure(
    config: SimulationConfig,
    path: str | Path,
    *,
    damage_type: str | None = None,
) -> Path:
    """Render the bridge geometry with the damaged elements highlighted.

    ``damage_type`` selects the stiffness profile rendered on the damaged side.
    Leaving it ``None`` uses ``config.damage.type``.
    """

    profile_name = damage_type or config.damage.type
    profile = config.damage.profile_for(profile_name)
    healthy = build_bridge_model(config, apply_damage=False)
    changed = build_bridge_model(config, apply_damage=True, damage_type=profile_name)
    damaged = set(profile.damaged_bays)
    zero = np.zeros(healthy.n_nodes)

    fig, axes = plt.subplots(2, 1, figsize=(11, 5.4), facecolor=BACKGROUND)
    _style_axis(
        axes[0],
        "Healthy bridge — truss side elevation",
        f"{config.model.span_m:.2f} m span · {config.model.n_bays} bays · first mode {healthy.natural_frequencies_hz[0]:.2f} Hz",
    )
    _draw_truss(axes[0], healthy, config.model.span_m, zero, amplitude_m=0.0, line_color=HEALTHY)

    reduction = float(profile.stiffness_reduction)
    _style_axis(
        axes[1],
        f"{profile_name.replace('_', ' ').title()} bridge — damaged deck elements in red",
        f"bays {sorted(damaged)} reduced by {reduction:.0%} · first mode {changed.natural_frequencies_hz[0]:.2f} Hz",
    )
    _draw_truss(
        axes[1],
        changed,
        config.model.span_m,
        zero,
        amplitude_m=0.0,
        damaged_elements=damaged,
        line_color=CHANGED,
    )

    fig.text(0.01, 0.01, DISCLAIMER, color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=170, facecolor=BACKGROUND, bbox_inches="tight")
    plt.close(fig)
    return destination


def _modal_assurance(healthy: BridgeModel, changed: BridgeModel, mode: int) -> float:
    """Modal Assurance Criterion between the healthy and changed mode shape."""

    phi_h = healthy.mode_shapes[:, mode]
    phi_c = changed.mode_shapes[:, mode]
    mass = healthy.M
    numerator = float(phi_h @ mass @ phi_c) ** 2
    denominator = float(phi_h @ mass @ phi_h) * float(phi_c @ mass @ phi_c)
    return numerator / denominator if denominator > 0 else 0.0


def save_mode_shape_figure(
    config: SimulationConfig,
    path: str | Path,
    *,
    damage_type: str | None = None,
) -> Path:
    """Render mode shapes plus the modal evidence that changes with damage.

    The shapes themselves barely move, so this figure also shows the two
    quantities that actually carry the damage signature: the frequency shift per
    mode and the Modal Assurance Criterion (MAC).  ``damage_type`` selects the
    stiffness profile rendered as the changed side; leaving it ``None`` uses
    ``config.damage.type``.
    """

    profile_name = damage_type or config.damage.type
    profile = config.damage.profile_for(profile_name)
    healthy = build_bridge_model(config, apply_damage=False)
    changed = build_bridge_model(config, apply_damage=True, damage_type=profile_name)
    n_show = min(4, healthy.n_modes)
    n_modes = healthy.n_modes
    amplitude = 0.055 * config.model.span_m
    x = np.linspace(0.0, config.model.span_m, healthy.n_nodes)

    fig = plt.figure(figsize=(15, 9.4), facecolor=BACKGROUND)
    outer = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.05, 1.0],
        left=0.04,
        right=0.96,
        top=0.78,
        bottom=0.10,
        hspace=0.55,
        wspace=0.16,
    )
    top = outer[0, :].subgridspec(1, n_show, wspace=0.30)

    for mode in range(n_show):
        ax = fig.add_subplot(top[0, mode])
        shape = _normalised_shape(healthy, mode)
        _style_axis(
            ax,
            f"Mode {mode + 1} · {healthy.natural_frequencies_hz[mode]:.2f} Hz",
            "healthy solid · changed dashed",
            title_loc="center",
            subtitle_loc="center",
        )
        _draw_truss(
            ax,
            healthy,
            config.model.span_m,
            shape,
            amplitude_m=amplitude,
            line_color=HEALTHY,
        )
        ax.plot(
            x,
            _normalised_shape(changed, mode) * amplitude,
            color=CHANGED,
            linestyle=(0, (4.0, 2.0)),
            linewidth=1.6,
            alpha=0.95,
            zorder=7,
        )

    fig.legend(
        handles=[
            plt.Line2D([], [], color=HEALTHY, linewidth=2.0, label="healthy"),
            plt.Line2D(
                [], [], color=CHANGED, linewidth=1.6, linestyle="--", label="changed"
            ),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.865),
        ncol=2,
        facecolor=PANEL,
        edgecolor=GRID,
        labelcolor=TEXT,
        fontsize=9,
    )

    # Frequency shift per mode: this is the actual damage signature.
    ax_shift = fig.add_subplot(outer[1, 0])
    _style_axis(
        ax_shift,
        "Frequency shift by mode",
        "negative = changed-stiffness bridge is slower",
        title_loc="center",
        subtitle_loc="center",
    )
    modes = np.arange(1, n_modes + 1)
    shifts = np.array(
        [
            (changed.natural_frequencies_hz[i] / healthy.natural_frequencies_hz[i] - 1.0) * 100.0
            for i in range(n_modes)
        ]
    )
    bars = ax_shift.bar(
        modes,
        shifts,
        color=[CHANGED if value < 0 else HEALTHY for value in shifts],
        width=0.6,
        edgecolor=BACKGROUND,
        linewidth=0.8,
    )
    for bar, value in zip(bars, shifts):
        ax_shift.annotate(
            f"{value:+.1f}%",
            xy=(bar.get_x() + bar.get_width() / 2.0, value),
            xytext=(0, -5 if value < 0 else 5),
            textcoords="offset points",
            ha="center",
            va="top" if value < 0 else "bottom",
            color=TEXT,
            fontsize=8.5,
            fontweight="bold",
        )
    ax_shift.axhline(0.0, color=MUTED, linewidth=0.8)
    ax_shift.set_xticks(modes)
    ax_shift.set_xticklabels([f"mode {i}" for i in modes])
    ax_shift.set_ylabel("shift vs healthy (%)", color=MUTED, fontsize=8)
    ax_shift.set_ylim(min(shifts) * 1.45, max(0.5, float(np.max(shifts)) * 1.35))

    # Modal table + explanation, centred inside the panel.
    ax_table = fig.add_subplot(outer[1, 1])
    ax_table.set_facecolor(PANEL)
    for spine in ax_table.spines.values():
        spine.set_color(GRID)
    ax_table.set_xticks([])
    ax_table.set_yticks([])
    ax_table.set_title(
        "Modal summary — evidence, not just pictures",
        color=TEXT,
        fontsize=11.5,
        fontweight="bold",
        loc="center",
        pad=10,
    )

    rows = [f"{'mode':>4}  {'healthy':>8}  {'changed':>8}  {'shift':>7}  {'MAC':>5}"]
    for i in range(n_modes):
        rows.append(
            f"{i + 1:>4}  {healthy.natural_frequencies_hz[i]:8.2f}  "
            f"{changed.natural_frequencies_hz[i]:8.2f}  "
            f"{shifts[i]:+6.2f}%  {_modal_assurance(healthy, changed, i):5.3f}"
        )
    ax_table.text(
        0.5,
        0.85,
        "\n".join(rows),
        transform=ax_table.transAxes,
        family="monospace",
        color=TEXT,
        fontsize=8.6,
        ha="center",
        va="top",
        linespacing=1.35,
    )

    explanation = [
        "MAC compares a mode's shape before and after",
        "damage. Near 1.0 means the shape is unchanged.",
        "The damage signature is the frequency drop",
        "(strongest in mode 1), not a visible shape change.",
        "Mode 2 has a node at mid-span, where damage is",
        "applied, so its frequency barely moves.",
    ]
    ax_table.text(
        0.5,
        0.43,
        "\n".join(explanation),
        transform=ax_table.transAxes,
        color=MUTED,
        fontsize=8.3,
        ha="center",
        va="top",
        multialignment="center",
        linespacing=1.45,
    )

    fig.suptitle(
        "Modal comparison — what changes when stiffness is reduced",
        color=TEXT,
        fontsize=15,
        fontweight="bold",
        x=0.5,
        y=0.965,
        ha="center",
    )
    fig.text(
        0.5,
        0.915,
        "Structural modes only (traffic mass excluded) · healthy solid vs changed dashed",
        color=MUTED,
        fontsize=9,
        ha="center",
    )
    fig.text(0.5, 0.018, DISCLAIMER, color=MUTED, fontsize=8, ha="center")
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=170, facecolor=BACKGROUND)
    plt.close(fig)
    return destination


def save_response_figure(
    config: SimulationConfig,
    path: str | Path,
    *,
    damage_type: str | None = None,
) -> Path:
    """Render the simulated waveform and spectrum for every traffic load case.

    Each row is one load case.  Within a row, healthy and changed-stiffness
    trials share the same traffic mass and target amplitude, so the spectral
    shift is the damage signature rather than a traffic effect.  Across rows the
    amplitude changes (no traffic < normal < heavy) and the absolute frequency
    moves down with added mass, which is why the baseline must be per load case.
    ``damage_type`` selects the stiffness profile rendered as the changed side.
    """

    profile_name = damage_type or config.damage.type
    fs = config.acquisition.sampling_rate_hz
    axis = config.acquisition.primary_axis
    cases = list(config.load_cases)

    fig, axes = plt.subplots(
        len(cases),
        2,
        figsize=(14.5, 3.5 * len(cases) + 1.6),
        facecolor=BACKGROUND,
        squeeze=False,
    )

    for row, case in enumerate(cases):
        model_healthy = build_scenario_model(config, "healthy", case.name)
        model_changed = build_scenario_model(
            config, "changed_stiffness", case.name, profile_name
        )
        trial_healthy = simulate_trial(model_healthy, config, "healthy", 1, case)
        trial_changed = simulate_trial(
            model_changed, config, "changed_stiffness", 1, case, damage_type=profile_name
        )
        target_rms = (
            case.target_rms_acceleration
            if case.target_rms_acceleration is not None
            else config.acquisition.target_rms_acceleration
        )
        title_case = case.name.replace("_", " ").title()

        ax = axes[row, 0]
        _style_axis(
            ax,
            f"{title_case} — accelerometer signal (trial 1)",
            f"traffic mass +{case.added_mass_ratio:.0%} · target RMS {target_rms:.2f} · axis {axis}",
        )
        ax.plot(
            trial_healthy.time_s,
            trial_healthy.axes[axis],
            color=HEALTHY,
            linewidth=0.7,
            alpha=0.85,
            label="healthy",
        )
        ax.plot(
            trial_changed.time_s,
            trial_changed.axes[axis],
            color=CHANGED,
            linewidth=0.7,
            alpha=0.80,
            label="changed stiffness",
        )
        ax.set_xlim(0, config.acquisition.duration_s)
        ax.set_xlabel("time (s)", color=MUTED, fontsize=8)
        ax.set_ylabel("acceleration", color=MUTED, fontsize=8)
        ax.legend(
            facecolor=PANEL,
            edgecolor=GRID,
            labelcolor=TEXT,
            fontsize=8,
            loc="upper right",
        )

        ax = axes[row, 1]
        _style_axis(
            ax,
            f"{title_case} — amplitude spectrum",
            "dominant peak shifts down when stiffness is reduced",
        )
        for trial, colour, label in (
            (trial_healthy, HEALTHY, "healthy"),
            (trial_changed, CHANGED, "changed stiffness"),
        ):
            frequencies, amplitudes = calculate_fft(trial.axes[axis], fs)
            ax.plot(frequencies, amplitudes, color=colour, linewidth=1.0, label=label)
            peak = int(np.argmax(amplitudes[1:]) + 1)
            ax.axvline(frequencies[peak], color=colour, linestyle="--", linewidth=0.9, alpha=0.6)
            ax.annotate(
                f"{frequencies[peak]:.2f} Hz",
                xy=(frequencies[peak], amplitudes[peak]),
                xytext=(6, 6),
                textcoords="offset points",
                color=colour,
                fontsize=9,
                fontweight="bold",
            )
        ax.set_xlim(0, min(40.0, fs / 2.0))
        ax.set_xlabel("frequency (Hz)", color=MUTED, fontsize=8)
        ax.set_ylabel("amplitude", color=MUTED, fontsize=8)
        ax.legend(
            facecolor=PANEL,
            edgecolor=GRID,
            labelcolor=TEXT,
            fontsize=8,
            loc="upper right",
        )

    fig.suptitle(
        "Same bridge, three traffic load cases — the frequency shift is the damage signature",
        color=TEXT,
        fontsize=14.5,
        fontweight="bold",
        x=0.5,
        y=0.985,
        ha="center",
    )
    fig.text(
        0.5,
        0.955,
        "Each row normalises to its own target RMS, so amplitude ordering is preserved "
        "and a per-load-case baseline is required.",
        color=MUTED,
        fontsize=8.8,
        ha="center",
    )
    fig.text(0.5, 0.005, DISCLAIMER, color=MUTED, fontsize=8, ha="center")
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(destination, dpi=170, facecolor=BACKGROUND)
    plt.close(fig)
    return destination


def save_animation(
    config: SimulationConfig,
    path: str | Path,
    frames: int = 72,
    fps: int = 18,
    duration_s: float = 0.5,
    load_case: str = DEFAULT_LOAD_CASE,
    damage_type: str | None = None,
) -> Path:
    """Render a slow-motion comparison driven by each bridge's real frequency.

    Both bridges start in phase, but each one oscillates at its own first natural
    frequency for the selected traffic load case.  Over the displayed window the
    changed-stiffness bridge completes fewer cycles, so the two visibly drift
    apart.  This is the point of the animation: the frequency drop is the
    observable that the signal pipeline detects.  ``damage_type`` selects the
    stiffness profile rendered as the changed side.
    """

    profile_name = damage_type or config.damage.type
    profile = config.damage.profile_for(profile_name)
    case = config.load_case(load_case)
    healthy = build_scenario_model(config, "healthy", case.name)
    changed = build_scenario_model(
        config, "changed_stiffness", case.name, profile_name
    )
    damaged = set(profile.damaged_bays)
    amplitude = 0.05 * config.model.span_m
    sensor_node = int(config.model.n_bays // 2)
    sensor_x = config.model.span_m * sensor_node / config.model.n_bays
    modes = (
        (healthy, HEALTHY, "Healthy", set(), _normalised_shape(healthy, 0)),
        (
            changed,
            CHANGED,
            f"{profile_name.replace('_', ' ').title()}",
            damaged,
            _normalised_shape(changed, 0),
        ),
    )

    f_healthy = float(healthy.natural_frequencies_hz[0])
    f_changed = float(changed.natural_frequencies_hz[0])
    cycles_healthy = f_healthy * duration_s
    cycles_changed = f_changed * duration_s

    times = np.linspace(0.0, duration_s, frames)
    playback_s = frames / fps
    slow_factor = playback_s / duration_s
    case_label = case.name.replace("_", " ")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), facecolor=BACKGROUND)

    def update(index: int):
        t = float(times[index])
        for ax, (model, colour, label, highlight, shape) in zip(axes, modes):
            frequency = float(model.natural_frequencies_hz[0])
            cycles = frequency * t
            displacement = shape * math.sin(2.0 * math.pi * frequency * t)
            ax.clear()
            _style_axis(
                ax,
                f"{label} — first mode at {frequency:.2f} Hz",
                f"{case_label} · t = {t:.3f} s · {cycles:.2f} of {frequency * duration_s:.2f} cycles",
            )
            _draw_truss(
                ax,
                model,
                config.model.span_m,
                displacement,
                amplitude_m=amplitude,
                damaged_elements=highlight,
                line_color=colour,
            )
            ax.scatter(
                [sensor_x],
                [displacement[sensor_node] * amplitude],
                s=54,
                facecolor=colour,
                edgecolor=BACKGROUND,
                linewidths=1.0,
                zorder=6,
            )

        fig.text(
            0.01,
            0.015,
            f"Same start phase · in {duration_s:.2f} s the healthy bridge completes "
            f"{cycles_healthy:.2f} cycles and the changed bridge {cycles_changed:.2f} "
            f"({(cycles_changed / cycles_healthy - 1.0) * 100.0:+.1f} %) · "
            f"shown {slow_factor:.0f}× slower than real time",
            color=MUTED,
            fontsize=8,
        )
        return []

    animation = FuncAnimation(fig, update, frames=frames, interval=1000.0 / fps, blit=False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    animation.save(destination, writer=PillowWriter(fps=fps), dpi=120, savefig_kwargs={"facecolor": BACKGROUND})
    plt.close(fig)
    return destination


def generate_visuals(
    config: SimulationConfig,
    output_dir: str | Path = "simulation/docs/figures",
    *,
    include_animation: bool = True,
    load_case: str = DEFAULT_LOAD_CASE,
    damage_type: str | None = None,
) -> list[Path]:
    """Render every figure and return the written paths.

    ``damage_type`` selects the stiffness profile rendered as the changed side.
    Leaving it ``None`` uses ``config.damage.type``.
    """

    root = Path(output_dir)
    written = [
        save_geometry_figure(config, root / "bridge-geometry.png", damage_type=damage_type),
        save_mode_shape_figure(config, root / "mode-shapes.png", damage_type=damage_type),
        save_response_figure(config, root / "response-comparison.png", damage_type=damage_type),
    ]
    if include_animation:
        written.append(
            save_animation(
                config,
                root / "bridge-animation.gif",
                load_case=load_case,
                damage_type=damage_type,
            )
        )
    return written
