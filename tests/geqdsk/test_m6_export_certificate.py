from __future__ import annotations

from pathlib import Path

from scripts.finalize_m6_exact_export_domain import build
from solver.free_boundary.domain import load_supported_domain


ROOT = Path("reference/expected_outputs")


def test_m6_export_certificate_is_the_validated_successor_of_local_only_domain() -> None:
    local_path = ROOT / "supported_current_domain_local_only.json"
    final_path = ROOT / "supported_current_domain.json"
    report_path = ROOT / "free_boundary_m6_qualification.json"
    validation_path = ROOT / "free_boundary_m6_geqdsk_validation/validation.json"
    local = load_supported_domain(local_path)
    final = load_supported_domain(final_path)
    expected = build(
        local_domain_path=local_path,
        report_path=report_path,
        validation_path=validation_path,
    )
    assert local.production_ready is False
    assert local.exact_geqdsk_qualified is False
    assert final.production_ready is True
    assert final.exact_geqdsk_qualified is True
    assert final.to_mapping() == expected
    assert final.certificate_id != local.certificate_id
