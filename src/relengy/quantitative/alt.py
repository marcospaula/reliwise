"""Accelerated life testing (ALT): life-stress relationships and acceleration factor.

Equations checked against the ReliaWiki pages on accelerated life testing.

    Arrhenius  L(V) = C · e^(B/V)            V in KELVIN, thermal stress
    Eyring     L(V) = (1/V) · e^(−(A − B/V)) V in KELVIN, thermal stress
    IPL        L(V) = 1 / (K · V^n)          non-thermal stress (fatigue, voltage)

Acceleration factor: how much the test speeds up the life.

    AF = L_use / L_accelerated

    Arrhenius: AF = e^(B·(1/V_use − 1/V_acc))
    IPL:       AF = (V_acc / V_use)^n

In Arrhenius, B = Ea/k, where Ea is the activation energy (eV) and k the
Boltzmann constant. Ea belongs to the failure *mechanism*. Two different
components that degrade by the same mechanism share Ea, and one component
subject to two mechanisms has no single Ea.

Besides the continuous life-stress relationships above (which match the fitters
of the `reliability` package), there are two AF models **per damage mechanism**
that are computed directly, without fitting a curve; each holds for one
specific mechanism:

    Coffin-Manson  AF = (ΔT_acc / ΔT_use)^m     thermomechanical fatigue (CYCLES)
    Hallberg-Peck  AF = (RH_acc/RH_use)^p · e^(B·(1/T_use − 1/T_acc))   corrosion (humidity)

The AF is physical only when the model's **mechanism** is the real one. Asking
for "the activation energy" of a component, or stacking humidity onto a test
when that mechanism does not occur in the field, are classic ALT pitfalls.
`equivalent_time_table` combines several mechanisms into a table of equivalent
test time per load condition.

---

**The `reliability` package does not use the literature's model names.** That
costs hours to anyone looking for `Fit_Weibull_Arrhenius` and not finding it.
See `MODEL_MAP`.
"""

from __future__ import annotations

import math
import warnings

# CODATA 2018. ReliaWiki quotes 8.6173303e-5 (CODATA 2014); the difference is
# irrelevant for engineering, but the source is recorded.
BOLTZMANN_EV_PER_K = 8.617333262e-5

# Below this, someone almost certainly passed Celsius thinking it was Kelvin.
# 200 K = −73 °C: no usual thermal ALT runs below that.
_SUSPICIOUS_KELVIN = 200.0


# ---------------------------------------------------------------------------
# Names: ReliaWiki / literature  ->  `reliability` package
# ---------------------------------------------------------------------------

MODEL_MAP: dict[str, str] = {
    "Arrhenius": "Exponential",             # Fit_Weibull_Exponential
    "Eyring": "Eyring",                     # Fit_Weibull_Eyring
    "Inverse Power Law": "Power",           # Fit_Weibull_Power
    "IPL": "Power",
    "Temperature-Humidity": "Dual_Exponential",
    "Temperature-NonThermal": "Power_Exponential",
    "Dual Power": "Dual_Power",             # two non-thermal stresses
}

STRESS_KIND: dict[str, str] = {
    "Arrhenius": "1 thermal (Kelvin)",
    "Eyring": "1 thermal (Kelvin)",
    "Inverse Power Law": "1 non-thermal",
    "Temperature-Humidity": "2 thermal",
    "Temperature-NonThermal": "thermal (stress_1) + non-thermal (stress_2)",
    "Dual Power": "2 non-thermal",
}


def fitter_name(model: str, distribution: str = "Weibull") -> str:
    """Name of the `reliability` fitter for a model as the literature names it.

    >>> fitter_name("Arrhenius")
    'Fit_Weibull_Exponential'
    >>> fitter_name("IPL", "Lognormal")
    'Fit_Lognormal_Power'
    """
    if model not in MODEL_MAP:
        raise KeyError(f"unknown model: {model!r}. Known: {sorted(MODEL_MAP)}")
    if distribution not in ("Weibull", "Lognormal", "Normal", "Exponential"):
        raise ValueError(f"unsupported distribution: {distribution!r}")
    return f"Fit_{distribution}_{MODEL_MAP[model]}"


# ---------------------------------------------------------------------------
# Temperature
# ---------------------------------------------------------------------------

def celsius_to_kelvin(c: float) -> float:
    return c + 273.15


def _check_kelvin(*temps: float) -> None:
    for t in temps:
        if t <= 0:
            raise ValueError(f"temperature {t} <= 0 K is impossible")
        if t < _SUSPICIOUS_KELVIN:
            warnings.warn(
                f"temperature {t} K = {t - 273.15:.1f} C. That looks like Celsius "
                "passed as Kelvin. Arrhenius and Eyring require KELVIN — use "
                "celsius_to_kelvin(). The error is silent and the AF comes out "
                "wrong by orders of magnitude.",
                UserWarning,
                stacklevel=3,
            )


def activation_energy_to_B(ea_ev: float) -> float:
    """B = Ea / k, with Ea in electron-volts."""
    if ea_ev <= 0:
        raise ValueError("activation energy must be positive")
    return ea_ev / BOLTZMANN_EV_PER_K


def B_to_activation_energy(b: float) -> float:
    """Inverse: Ea = B · k. Useful as a sanity check: typical Ea lies between 0.3 and 1.5 eV."""
    return b * BOLTZMANN_EV_PER_K


# ---------------------------------------------------------------------------
# Life-stress relationships
# ---------------------------------------------------------------------------

def arrhenius_life(v: float, c: float, b: float) -> float:
    """L(V) = C·e^(B/V), V in Kelvin."""
    _check_kelvin(v)
    return c * math.exp(b / v)


def eyring_life(v: float, a: float, b: float) -> float:
    """L(V) = (1/V)·e^(−(A − B/V)), V in Kelvin."""
    _check_kelvin(v)
    return (1.0 / v) * math.exp(-(a - b / v))


def ipl_life(v: float, k: float, n: float) -> float:
    """L(V) = 1/(K·V^n). V is a non-thermal stress (voltage, load, pressure)."""
    if v <= 0 or k <= 0:
        raise ValueError("V and K must be positive")
    return 1.0 / (k * v**n)


# ---------------------------------------------------------------------------
# Acceleration factors
# ---------------------------------------------------------------------------

def arrhenius_af(v_use: float, v_accelerated: float, *,
                 b: float | None = None, ea_ev: float | None = None) -> float:
    """AF = e^(B·(1/V_use − 1/V_acc)). Give B **or** the activation energy."""
    if (b is None) == (ea_ev is None):
        raise ValueError("give exactly one of: b or ea_ev")
    _check_kelvin(v_use, v_accelerated)
    if v_accelerated <= v_use:
        raise ValueError(
            f"the accelerated stress ({v_accelerated} K) must be HIGHER than the "
            f"use stress ({v_use} K); otherwise there is no acceleration"
        )
    b = activation_energy_to_B(ea_ev) if b is None else b
    return math.exp(b * (1.0 / v_use - 1.0 / v_accelerated))


def ipl_af(v_use: float, v_accelerated: float, n: float) -> float:
    """AF = (V_acc / V_use)^n. Independent of K."""
    if v_use <= 0 or v_accelerated <= 0:
        raise ValueError("stresses must be positive")
    if v_accelerated <= v_use:
        raise ValueError("the accelerated stress must be higher than the use stress")
    if n <= 0:
        raise ValueError("n must be positive (life falls as stress rises)")
    return (v_accelerated / v_use) ** n


def eyring_af(v_use: float, v_accelerated: float, b: float) -> float:
    """AF = (V_acc/V_use) · e^(B·(1/V_use − 1/V_acc)).

    It differs from Arrhenius by the linear factor V_acc/V_use, which is > 1.
    So for the same B, Eyring accelerates **more** than Arrhenius. This matters
    when comparing the two models fitted to the same data: a smaller B in
    Eyring can describe the same physics.
    """
    _check_kelvin(v_use, v_accelerated)
    if v_accelerated <= v_use:
        raise ValueError("the accelerated stress must be higher than the use stress")
    return (v_accelerated / v_use) * math.exp(b * (1.0 / v_use - 1.0 / v_accelerated))


def coffin_manson_af(dt_use: float, dt_accelerated: float, m: float) -> float:
    """AF = (ΔT_acc / ΔT_use)^m, for thermomechanical fatigue (thermal cycling).

    The AF counts **cycles**: how many field cycles one test cycle is worth.
    It says nothing about hours. ΔT is the *amplitude* of the thermal cycle;
    the absolute temperature does not enter.

    The exponent m belongs to the cracking mechanism: ~1 for ductile materials,
    ~2 for Sn-Pb solder, ~4 for cracks in hard alloys, up to ~9 for brittle
    materials. Guessing m means guessing the AF, as with Ea in Arrhenius.

    This is the "pure" Coffin-Manson model. The Norris-Landzberg extension adds
    a cycling-frequency term and an Arrhenius term on the cycle's maximum
    temperature; use it when test and field cycling frequencies differ widely.

    >>> round(coffin_manson_af(76.0, 205.0, m=4.0), 1)   # ΔT_use=76, ΔT_acc=205 C
    52.9
    """
    if dt_use <= 0 or dt_accelerated <= 0:
        raise ValueError("thermal-cycle amplitudes ΔT must be positive")
    if dt_accelerated <= dt_use:
        raise ValueError(
            f"the accelerated ΔT ({dt_accelerated}) must be LARGER than the use ΔT "
            f"({dt_use}); otherwise there is no acceleration"
        )
    if m <= 0:
        raise ValueError("the Coffin-Manson exponent m must be positive")
    return (dt_accelerated / dt_use) ** m


def hallberg_peck_af(v_use: float, v_accelerated: float,
                     rh_use: float, rh_accelerated: float, *, p: float,
                     b: float | None = None, ea_ev: float | None = None) -> float:
    """AF = (RH_acc/RH_use)^p · e^(B·(1/V_use − 1/V_acc)), for humidity corrosion.

    Peck's humidity term multiplies the temperature Arrhenius term (V in
    KELVIN). Give B **or** the activation energy, as in `arrhenius_af`. Peck's
    exponent p is typically ~2.7–3 (e.g. bond pad corrosion).

    RH can be given as a fraction (0.85) or a percentage (85): only the ratio
    RH_acc/RH_use appears, so the unit cancels, as long as both use the same one.

    Use this two-stress model only if the real mechanism **depends on
    humidity**. Adding humidity "to be safe" accelerates along a path that may
    not occur in the field (a classic pitfall).

    >>> # it factorizes: humidity part × Arrhenius part
    >>> af = hallberg_peck_af(305.15, 358.15, 0.5, 0.9, p=3.0, ea_ev=0.8)
    >>> af > arrhenius_af(305.15, 358.15, ea_ev=0.8)   # humidity adds acceleration
    True
    """
    if rh_use <= 0 or rh_accelerated <= 0:
        raise ValueError("relative humidities must be positive")
    if rh_accelerated <= rh_use:
        raise ValueError(
            f"the accelerated RH ({rh_accelerated}) must be HIGHER than the use RH "
            f"({rh_use}); otherwise the humidity term does not accelerate"
        )
    if p <= 0:
        raise ValueError("the Peck exponent p must be positive")
    humidity = (rh_accelerated / rh_use) ** p
    return humidity * arrhenius_af(v_use, v_accelerated, b=b, ea_ev=ea_ev)


def extrapolate_life(life_accelerated: float, af: float) -> float:
    """Life at use conditions = accelerated life × AF."""
    if af < 1.0:
        raise ValueError(f"AF = {af} < 1: the test accelerated nothing")
    return life_accelerated * af


def required_test_time(target_life_use: float, af: float) -> float:
    """Accelerated test time equivalent to a target life at use conditions.

    The name deliberately does NOT start with `test_`: pytest collects any
    function with that prefix, even from production modules imported by tests.
    """
    if af < 1.0:
        raise ValueError("AF < 1")
    return target_life_use / af


# ---------------------------------------------------------------------------
# Equivalent-time table per load condition
# ---------------------------------------------------------------------------

def _af_from_spec(spec: dict) -> float:
    """Computes the AF of one table row according to its mechanism's model."""
    model = spec["model"]
    if model == "arrhenius":
        return arrhenius_af(spec["v_use"], spec["v_accelerated"],
                            b=spec.get("b"), ea_ev=spec.get("ea_ev"))
    if model == "eyring":
        return eyring_af(spec["v_use"], spec["v_accelerated"], spec["b"])
    if model == "ipl":
        return ipl_af(spec["v_use"], spec["v_accelerated"], spec["n"])
    if model == "coffin_manson":
        return coffin_manson_af(spec["dt_use"], spec["dt_accelerated"], spec["m"])
    if model == "hallberg_peck":
        return hallberg_peck_af(spec["v_use"], spec["v_accelerated"],
                                spec["rh_use"], spec["rh_accelerated"],
                                p=spec["p"], b=spec.get("b"), ea_ev=spec.get("ea_ev"))
    raise KeyError(
        f"unknown model {model!r}; expected one of: arrhenius, eyring, ipl, "
        "coffin_manson, hallberg_peck"
    )


def equivalent_time_table(loadings: list[dict]) -> list[dict]:
    """Combines several mechanisms into a table of **equivalent test time**.

    Each `loading` describes one damage mechanism: its model, the use and test
    conditions, and the target life at use conditions. For each row the function
    returns the AF and the test time that reproduces that target life
    (`target_life_use / AF`).

    Keeping the results as equivalent time per load condition, in one table,
    lets you compare mechanisms side by side and see which one **drives the
    test plan** (the one with the longest equivalent time).

    Expected keys in each `loading`:
        mecanismo    free-text label (e.g. "operation (HTOL)")
        model        arrhenius | eyring | ipl | coffin_manson | hallberg_peck
        target_life_use   target life at use (h for thermal/humidity; cycles for CM)
        unit         (optional) life unit, used only as a label; default "h"
        + the model's parameters (see `_af_from_spec` and the AF functions)

    Returns a list of dicts with: mecanismo, model, af, target_life_use,
    tempo_ensaio_equivalente, unit.

    >>> tab = equivalent_time_table([
    ...     {"mecanismo": "operação", "model": "arrhenius", "ea_ev": 0.7,
    ...      "v_use": celsius_to_kelvin(87), "v_accelerated": celsius_to_kelvin(125),
    ...      "target_life_use": 12000.0},
    ...     {"mecanismo": "termomecânico", "model": "coffin_manson", "m": 4.0,
    ...      "dt_use": 76.0, "dt_accelerated": 205.0,
    ...      "target_life_use": 54750.0, "unit": "ciclos"},
    ... ])
    >>> round(tab[0]["af"], 1), round(tab[0]["tempo_ensaio_equivalente"])
    (8.6, 1394)
    >>> round(tab[1]["af"], 1), round(tab[1]["tempo_ensaio_equivalente"])
    (52.9, 1034)
    """
    tabela = []
    for spec in loadings:
        af = _af_from_spec(spec)
        alvo = spec["target_life_use"]
        tabela.append({
            "mecanismo": spec.get("mecanismo", spec["model"]),
            "model": spec["model"],
            "af": af,
            "target_life_use": alvo,
            "tempo_ensaio_equivalente": required_test_time(alvo, af),
            "unit": spec.get("unit", "h"),
        })
    return tabela
