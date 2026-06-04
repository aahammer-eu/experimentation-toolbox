"""Tests fuer die einheitliche VariantSummary-Struktur im Output aller Tools."""
from experimentation import tools

SUMMARY_FIELDS = {"point_estimate", "sample_size", "exposure", "dispersion"}


def test_binary_summary_fields():
    summary = tools.ab_test_binary(120, 1000, 150, 1000)["summary_a"]
    assert set(summary) == SUMMARY_FIELDS
    assert summary["sample_size"] == 1000          # trials
    assert 0.0 <= summary["point_estimate"] <= 1.0  # Rate
    assert summary["exposure"] is None
    assert summary["dispersion"] is None


def test_counts_summary_fields():
    summary = tools.ab_test_counts(300, 1000, 350, 1000)["summary_a"]
    assert set(summary) == SUMMARY_FIELDS
    assert summary["exposure"] == 1000
    assert summary["point_estimate"] > 0            # Rate
    assert summary["sample_size"] is None
    assert summary["dispersion"] is None


def test_continuous_summary_fields():
    summary = tools.ab_test_continuous([1, 2, 3, 4, 5], [2, 3, 4, 5, 6])["summary_a"]
    assert set(summary) == SUMMARY_FIELDS
    assert summary["sample_size"] == 5
    assert summary["point_estimate"] == 3.0         # Mittelwert
    assert summary["dispersion"] > 0                # SD
    assert summary["exposure"] is None


def test_both_variants_present_and_consistent():
    result = tools.ab_test_binary(120, 1000, 150, 1000)
    assert set(result["summary_a"]) == set(result["summary_b"]) == SUMMARY_FIELDS
