"""The method choice reconciles Abernethy (always MRR) with ReliaSoft
(MLE under heavy/uneven censoring or interval data)."""
import pytest

from math import log

from reliwise.quantitative.fitting import (
    HEAVY_CENSORING_FRACTION, RANDOM_FAILURE_BAND, SMALL_SAMPLE_FAILURES,
    WeibullDiagnosis, fit_diagnostic, r_for_confidence, recommend_method, weibayes,
)


def _diag(beta_mrr: float) -> WeibullDiagnosis:
    """Minimal diagnosis, only to exercise regime() with a controlled beta."""
    return WeibullDiagnosis(beta_mrr=beta_mrr, eta_mrr=100.0, beta_mle=beta_mrr,
                            eta_mle=100.0, n_failures=10, n_censored=0)


def _diag_ratio(ratio: float) -> WeibullDiagnosis:
    """Diagnosis with a controlled beta_mle/beta_mrr ratio, for the batch signal."""
    return WeibullDiagnosis(beta_mrr=2.0, eta_mrr=100.0, beta_mle=2.0 * ratio,
                            eta_mle=100.0, n_failures=10, n_censored=0)

def test_small_sample_light_censoring_uses_rrx():
    """The case where both sources agree: MRR."""
    r = recommend_method(n_failures=8, n_censored=1)
    assert r.method == "RRX"
    assert "agree" in r.reason

def test_heavy_censoring_flips_to_mle():
    """Where Abernethy ('MLE not recommended') and ReliaSoft disagree: ReliaSoft wins."""
    r = recommend_method(n_failures=3, n_censored=17)   # 85% censurado
    assert r.method == "MLE"
    assert "heavy censoring" in r.reason

def test_heavy_censoring_with_small_sample_warns_about_mle_bias():
    r = recommend_method(n_failures=3, n_censored=17)
    assert r.caution is not None
    assert "biased" in r.caution
    assert "predictr" in r.caution or "Weibayes" in r.caution

def test_uneven_censoring_flips_to_mle_even_when_light():
    """Uneven censoring is the analyst's judgement; it cannot be inferred from the counts."""
    r = recommend_method(n_failures=10, n_censored=1, uneven_censoring=True)
    assert r.method == "MLE"
    assert "uneven censoring" in r.reason

def test_interval_data_forces_mle():
    r = recommend_method(n_failures=10, n_censored=0, interval_data=True)
    assert r.method == "MLE"
    assert "interval data" in r.reason

def test_zero_failures_cannot_use_rank_regression():
    r = recommend_method(n_failures=0, n_censored=25)
    assert r.method == "MLE"
    assert "Weibayes" in (r.caution or "")

def test_threshold_boundary_is_inclusive():
    """Exactly 50% censoring already counts as heavy."""
    assert HEAVY_CENSORING_FRACTION == 0.5
    assert recommend_method(10, 10).method == "MLE"     # 50% -> pesada
    assert recommend_method(10, 9).method == "RRX"      # 47% -> leve

def test_small_sample_boundary():
    assert SMALL_SAMPLE_FAILURES == 20
    assert "small sample" in recommend_method(20, 0).reason
    assert "small sample" not in recommend_method(21, 0).reason

def test_diagnosis_exposes_censoring_fraction_and_recommendation():
    d = fit_diagnostic([30, 49, 82, 90, 96], [10, 45, 100])
    assert d.censoring_fraction == pytest.approx(3 / 8)
    assert d.recommendation().method == "RRX"          # 37.5% -> leve
    assert "RECOMMENDED METHOD" in d.report()

def test_report_changes_when_interval_data_declared():
    d = fit_diagnostic([30, 49, 82, 90, 96], [10, 45, 100])
    assert "RRX" in d.report()
    assert "MLE" in d.report(interval_data=True).split("RECOMMENDED METHOD")[1]

@pytest.mark.parametrize("failures", [[], [50]])
def test_fit_diagnostic_needs_two_failures_and_points_to_weibayes(failures):
    """0 or 1 failure: a domain error pointing to Weibayes, raised before the dependency fails opaquely."""
    with pytest.raises(ValueError, match="at least 2 failures"):
        fit_diagnostic(failures, right_censored=[100, 100])
    with pytest.raises(ValueError, match="Weibayes"):
        fit_diagnostic(failures)


def test_regime_uses_a_band_around_one_not_exact_equality():
    """A fitted beta never lands on exactly 1.0: the 'random' branch is a band."""
    assert RANDOM_FAILURE_BAND == 0.05
    assert "infant mortality" in _diag(0.90).regime()      # below the band
    assert "random failures" in _diag(0.95).regime()       # borda inferior
    assert "random failures" in _diag(1.00).regime()
    assert "random failures" in _diag(1.05).regime()       # borda superior (inclusiva)
    assert "early wear-out" in _diag(1.10).regime()        # above the band
    assert "rapid old-age" in _diag(5.0).regime()


def test_batch_margin_exposes_signed_distance_to_the_cutoff():
    """The boolean hides the degree; batch_margin shows how far from the cutoff."""
    blatant = _diag_ratio(0.20)
    marginal = _diag_ratio(0.74)
    clean = _diag_ratio(0.90)

    assert blatant.batch_suspected and marginal.batch_suspected
    assert not clean.batch_suspected

    # positive when suspected, and larger = stronger
    assert blatant.batch_margin == pytest.approx(0.55)
    assert marginal.batch_margin == pytest.approx(0.01)
    assert blatant.batch_margin > marginal.batch_margin
    # negative when there is headroom
    assert clean.batch_margin == pytest.approx(-0.15)


def test_report_shows_how_far_past_the_batch_line_not_just_the_flag():
    """0.74 and 0.20 raise the same flag; the report tells them apart by the distance."""
    marginal = _diag_ratio(0.74).report()
    blatant = _diag_ratio(0.20).report()

    assert "0.010" in marginal and "0.75" in marginal     # borderline: 0.01 from the cutoff
    assert "0.550" in blatant                              # glaring: 0.55 from the cutoff
    assert marginal != blatant                             # they do not read the same

    # with no suspicion, the ratio line still states the side (headroom above the cutoff)
    assert "above the 0.75 batch line" in _diag_ratio(0.90).report()


def test_weibayes_matches_handbook_eq_6_1():
    """6 units at 150 min, zero failures, beta=2.024 -> eta ~ 363.6 (Eq. 6-1, r=1)."""
    assert weibayes([150.0] * 6, beta=2.024, r=1.0) == pytest.approx(363.6, abs=0.1)


def test_r_for_confidence_levels():
    """r = -ln(1-C): 63.2% -> 1, 90% -> 2.303 (ch. 6.3)."""
    assert r_for_confidence(0.632) == pytest.approx(1.0, abs=1e-3)
    assert r_for_confidence(0.90) == pytest.approx(2.302585, abs=1e-6)


def test_weibayes_is_the_fixed_beta_mle():
    """The closed form is the MLE of eta with fixed beta: maximum log-likelihood."""
    beta = 2.5
    failures = [120.0, 200.0]
    times = failures + [150.0, 150.0, 300.0]           # + suspensoes
    eta = weibayes(times, beta=beta, r=len(failures))

    def loglik(e: float) -> float:
        return (len(failures) * (log(beta) - beta * log(e))
                + (beta - 1) * sum(log(t) for t in failures)
                - sum((t / e) ** beta for t in times))

    assert loglik(eta) > loglik(eta * 1.02)            # eta is the argmax
    assert loglik(eta) > loglik(eta * 0.98)


def test_weibayes_rejects_bad_inputs():
    with pytest.raises(ValueError):
        weibayes([100.0, 200.0], beta=2.0, r=0.0)      # r must be > 0
    with pytest.raises(ValueError):
        weibayes([], beta=2.0)                          # times vazio
    with pytest.raises(ValueError):
        r_for_confidence(1.0)                           # C outside (0, 1)
