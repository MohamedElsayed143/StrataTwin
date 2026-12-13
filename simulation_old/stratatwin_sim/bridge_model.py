"""Reduced-order 1D beam idealisation of a simply supported truss bridge.

The bridge is represented as an Euler-Bernoulli beam discretised into
``n_bays`` finite elements.  Each node carries a vertical displacement and a
rotation; the two end vertical displacements are fixed to model simple supports.
The resulting generalised eigenproblem gives the natural frequencies and mode
shapes used for the synthetic vibration response.

This is a deliberately simplified 1D bending idealisation, not a 3D truss
finite-element model.  It does not represent individual truss members, joints,
or connection details and must not be presented as a validated structural
simulation.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.linalg import eigh

from .config import SimulationConfig


class NodeError(ValueError):
    """Raised when a node reference cannot be resolved to a free degree of freedom."""


@dataclass(frozen=True)
class BridgeModel:
    """Solved modal properties of the reduced-order bridge."""

    n_bays: int
    n_nodes: int
    n_dofs: int
    free_dof_indices: np.ndarray
    element_ei: np.ndarray          # bending stiffness per element (scaled)
    mass_per_length: float
    M: np.ndarray                   # reduced mass matrix
    K: np.ndarray                   # reduced stiffness matrix
    eigenvalues: np.ndarray         # omega^2, ascending
    mode_shapes: np.ndarray         # (n_dofs, n_modes), mass-normalised
    natural_frequencies_hz: np.ndarray

    @property
    def n_modes(self) -> int:
        return self.mode_shapes.shape[1]

    def vertical_dof(self, spec: str | int) -> int:
        """Return the reduced index of the vertical DOF at a node."""

        node = resolve_global_node(spec, self.n_bays)
        if node in (0, self.n_bays):
            raise NodeError(
                f"node {node} is a support and has no free vertical degree of freedom"
            )
        global_dof = 2 * node
        matches = np.flatnonzero(self.free_dof_indices == global_dof)
        if matches.size != 1:
            raise NodeError(f"vertical DOF for node {node} is not free")
        return int(matches[0])

    def vertical_mode_shape(self, mode: int) -> np.ndarray:
        """Return the vertical displacement at every node for one mode.

        Supports are always zero.  The result has ``n_nodes`` entries in span
        order, which makes it directly usable for plotting a deflected bridge.
        """

        if not (0 <= mode < self.n_modes):
            raise IndexError(f"mode {mode} is outside [0, {self.n_modes})")

        shape = np.zeros(self.n_nodes, dtype=float)
        for node in range(1, self.n_bays):
            shape[node] = float(self.mode_shapes[self.vertical_dof(node), mode])
        return shape


def resolve_global_node(spec: str | int, n_bays: int) -> int:
    """Resolve a node spec to a global node index in ``[0, n_bays]``."""

    if isinstance(spec, bool):
        raise NodeError("node reference must be a string or integer, not a boolean")
    if isinstance(spec, (int, np.integer)):
        node = int(spec)
    elif isinstance(spec, str):
        key = spec.strip().lower()
        if key == "midspan":
            node = n_bays // 2
        elif key in {"quarter", "quarter-span", "quarter_span"}:
            node = int(round(n_bays * 0.25))
        elif key in {"three-quarter", "three-quarter-span"}:
            node = int(round(n_bays * 0.75))
        elif key in {"left-support", "left_support"}:
            node = 0
        elif key in {"right-support", "right_support"}:
            node = n_bays
        else:
            raise NodeError(f"unrecognised node reference: {spec!r}")
    else:
        raise NodeError(f"unrecognised node reference: {spec!r}")

    if not (0 <= node <= n_bays):
        raise NodeError(f"node {node} is outside the bridge span [0, {n_bays}]")
    return node


def _beam_element_matrices(
    length: float, ei: float, mass_per_length: float
) -> tuple[np.ndarray, np.ndarray]:
    """Euler-Bernoulli beam element stiffness and consistent mass matrices."""

    L = length
    stiffness = (ei / L ** 3) * np.array(
        [
            [12.0, 6.0 * L, -12.0, 6.0 * L],
            [6.0 * L, 4.0 * L ** 2, -6.0 * L, 2.0 * L ** 2],
            [-12.0, -6.0 * L, 12.0, -6.0 * L],
            [6.0 * L, 2.0 * L ** 2, -6.0 * L, 4.0 * L ** 2],
        ],
        dtype=float,
    )
    mass = (mass_per_length * L / 420.0) * np.array(
        [
            [156.0, 22.0 * L, 54.0, -13.0 * L],
            [22.0 * L, 4.0 * L ** 2, 13.0 * L, -3.0 * L ** 2],
            [54.0, 13.0 * L, 156.0, -22.0 * L],
            [-13.0 * L, -3.0 * L ** 2, -22.0 * L, 4.0 * L ** 2],
        ],
        dtype=float,
    )
    return stiffness, mass


def _assemble(
    n_bays: int,
    length: float,
    element_ei: np.ndarray,
    mass_per_length: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n_nodes = n_bays + 1
    total_dofs = 2 * n_nodes
    stiffness = np.zeros((total_dofs, total_dofs), dtype=float)
    mass = np.zeros((total_dofs, total_dofs), dtype=float)

    for element in range(n_bays):
        k_e, m_e = _beam_element_matrices(length, element_ei[element], mass_per_length)
        start = 2 * element
        dof = slice(start, start + 4)
        stiffness[dof, dof] += k_e
        mass[dof, dof] += m_e

    # Simply supported: vertical displacement fixed at the two end nodes.
    fixed = np.array([0, total_dofs - 2], dtype=int)
    free = np.setdiff1d(np.arange(total_dofs), fixed)
    reduced_stiffness = stiffness[np.ix_(free, free)]
    reduced_mass = mass[np.ix_(free, free)]
    return reduced_stiffness, reduced_mass, free


def _solve(
    stiffness: np.ndarray, mass: np.ndarray, n_modes: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    eigenvalues, eigenvectors = eigh(stiffness, mass)
    eigenvalues = np.clip(eigenvalues, 0.0, None)
    eigenvectors = eigenvectors[:, :n_modes]

    for i in range(eigenvectors.shape[1]):
        phi = eigenvectors[:, i]
        norm = math.sqrt(float(phi @ mass @ phi))
        if norm == 0:
            raise ValueError("degenerate mode shape with zero mass norm")
        eigenvectors[:, i] = phi / norm

    frequencies = np.sqrt(eigenvalues[:n_modes]) / (2.0 * math.pi)
    return eigenvalues[:n_modes], eigenvectors, frequencies


def build_bridge_model(
    config: SimulationConfig,
    *,
    apply_damage: bool = False,
    mass_scale: float = 1.0,
    damage_type: str | None = None,
) -> BridgeModel:
    """Build and solve the reduced-order beam model.

    The element bending stiffness is calibrated so the healthy first natural
    frequency matches ``model.target_first_frequency_hz``.  Damage reduces the
    bending stiffness of selected elements, which lowers the natural
    frequencies.  ``damage_type`` selects the explicit proxy profile; leaving it
    ``None`` uses ``config.damage.type``.  ``mass_scale`` is applied after
    calibration so the sensitivity analysis can demonstrate the ``f ~ 1/sqrt(m)``
    relationship.
    """

    if not math.isfinite(mass_scale) or mass_scale <= 0:
        raise ValueError("mass_scale must be positive")

    m = config.model
    n_bays = m.n_bays
    n_nodes = n_bays + 1
    length = m.span_m / n_bays
    mass_per_length = m.deck_mass_kg / m.span_m

    element_ei = np.ones(n_bays, dtype=float)
    stiffness, mass, free = _assemble(n_bays, length, element_ei, mass_per_length)
    raw_eigenvalues = eigh(stiffness, mass, eigvals_only=True)
    raw_first_hz = math.sqrt(max(raw_eigenvalues[0], 0.0)) / (2.0 * math.pi)
    if raw_first_hz <= 0:
        raise ValueError("degenerate model: first natural frequency is zero")

    element_ei *= (m.target_first_frequency_hz / raw_first_hz) ** 2

    if apply_damage:
        profile = config.damage.profile_for(damage_type)
        for element in profile.damaged_bays:
            element_ei[element] *= (1.0 - profile.stiffness_reduction)

    if mass_scale != 1.0:
        mass_per_length = mass_per_length * mass_scale

    stiffness, mass, free = _assemble(n_bays, length, element_ei, mass_per_length)
    eigenvalues, mode_shapes, frequencies = _solve(stiffness, mass, m.n_modes)

    return BridgeModel(
        n_bays=n_bays,
        n_nodes=n_nodes,
        n_dofs=len(free),
        free_dof_indices=free,
        element_ei=element_ei,
        mass_per_length=mass_per_length,
        M=mass,
        K=stiffness,
        eigenvalues=eigenvalues,
        mode_shapes=mode_shapes,
        natural_frequencies_hz=frequencies,
    )
