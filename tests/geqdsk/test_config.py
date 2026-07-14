from __future__ import annotations

from copy import deepcopy
import json

import pytest

from solver.geqdsk.config import config_from_mapping, load_geqdsk_config


CONFIG_PATH = "reference/inputs/geqdsk_physical_scale.json"


def config_mapping() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as source:
        return json.load(source)


def test_checked_in_physical_config_is_explicit_and_non_square() -> None:
    config = load_geqdsk_config(CONFIG_PATH)
    assert config.scale.reference_major_radius_m == 1.7
    assert config.scale.reference_magnetic_field_t == 3.2
    assert config.grid.NW == 65 and config.grid.NH == 67
    assert config.grid.NW != config.grid.NH
    assert config.pressure.reference_surface == "boundary"
    assert config.f_profile.reference_f_m_t == pytest.approx(
        config.rcentr_m * config.bcentr_t
    )
    assert config.limiter.mode == "none" and len(config.limiter.points_m) == 0
    assert len(config.config_sha256) == 64


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        (lambda value: value.pop("reference_major_radius_m"), "major_radius"),
        (lambda value: value.update(toroidal_field_sign=-1), "agree with bcentr"),
        (
            lambda value: value["f_profile"].update(branch_sign=-1),
            "agree with",
        ),
        (lambda value: value["pressure"].pop("reference_pressure_pa"), "finite"),
        (lambda value: value.update(flux_convention="total_wb"), "flux_convention"),
        (
            lambda value: value["limiter"].update(
                points_m=[{"R_m": 1.0, "Z_m": 0.0}]
            ),
            "cannot include points",
        ),
    ],
)
def test_config_rejects_missing_scale_or_conflicting_physics(mutation, message: str) -> None:
    value = deepcopy(config_mapping())
    mutation(value)
    with pytest.raises(ValueError, match=message):
        config_from_mapping(value)


def test_explicit_profile_reference_uses_declared_normalized_flux() -> None:
    value = config_mapping()
    value["pressure"] = {
        "reference_surface": "explicit",
        "reference_psi_hat": 0.001,
        "reference_pressure_pa": 10.0,
        "negative_policy": "warn_experimental",
    }
    config = config_from_mapping(value)
    assert config.pressure.reference_psi_wb_per_rad == pytest.approx(
        1.7**2 * 3.2 * 0.001
    )
