"""How well each community's cut-off levels are known: the river twin's levels are the prior belief, and every radar
observation of the community at a known gauge level is evidence (docs/early-warning.md, "Thresholds from
observations").

A community's `at_risk_below` level is the gauge level at or below which it is no longer connected; `isolated_below` is
the one at or below which it has no route at all. Neither is measured directly. The river twin estimates them from
the water occurrence. Every NISAR pass and Sentinel-1 scene that judged the community says on which side of each level
the river was that day. An observation can be wrong (a misread scene, a lake lagging the gauge), with a rate per
sensor.

The belief over a level is a discrete distribution over candidate levels every `step_cm` across the gauge record, plus
"never": the community keeps that route down to the lowest level of the record. The prior is a normal around the twin's
level (a step below the levels it swept when the twin never sees the community lose that route). Its spread is learnt
from every community's observations at once (empirical Bayes): the further the twin is from what the radar sees, the
less it is trusted. Each observation then weighs every candidate level by 1 - error where they agree and by error where
they do not. A new pass or scene updates the belief; nothing else has to change.

Plain Python: a belief has a few hundred candidates, and an observation's weight is a step over them, so a sorted
running sum gives the likelihood of any number of observations at once.
"""

import math
from dataclasses import dataclass, field
from datetime import date

STATUSES = ("connected", "at_risk", "isolated")
SENSORS = ("nisar", "sentinel1")
# Chance that one observation reads a community on the wrong side of a level: NISAR (L band) is the method's own
# radar; Sentinel-1 (C band) reads wind-roughened water as land and sees little under trees
DEFAULT_ERROR_RATES = {"nisar": 0.05, "sentinel1": 0.15}
# Spreads (cm) the prior around the twin's level may take, and the one used when no observation tells them apart
PRIOR_SD_CANDIDATES_CM = (25.0, 50.0, 100.0, 200.0, 400.0)
DEFAULT_PRIOR_SD_CM = 100.0
# The two levels of a community: the statuses that show each one is at or above the gauge level of the day
EVENTS = {"at_risk": ("at_risk", "isolated"), "isolated": ("isolated",)}


@dataclass(frozen=True)
class Observation:
    """A community's status on one pass or scene, at the gauge level of its day."""

    day: date
    level_cm: float
    status: str
    sensor: str = "nisar"

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"an observation is {', '.join(STATUSES)}; got {self.status!r}")
        if self.sensor not in SENSORS:
            raise ValueError(f"unknown sensor {self.sensor!r}; known: {', '.join(SENSORS)}")
        if not math.isfinite(self.level_cm):
            raise ValueError("an observation needs the gauge level of its day")


@dataclass(frozen=True)
class LevelBelief:
    """How likely each candidate level is to be the threshold: `p_never` that no level of the record is (the community
    keeps that route down to the lowest one), `p_levels` for each of `levels_cm` (ascending). They sum to 1."""

    levels_cm: tuple[float, ...]
    p_never: float
    p_levels: tuple[float, ...]

    def quantile(self, q: float) -> float | None:
        """The lowest level at or below which the threshold lies with probability `q`; None when that is "never"."""
        if self.p_never >= q:
            return None
        cumulative = self.p_never
        for level, p in zip(self.levels_cm, self.p_levels, strict=True):
            cumulative += p
            if cumulative >= q - 1e-12:
                return level
        return self.levels_cm[-1]

    @property
    def median(self) -> float | None:
        return self.quantile(0.5)

    def range(self, low: float = 0.1, high: float = 0.9) -> tuple[float | None, float | None]:
        return self.quantile(low), self.quantile(high)


@dataclass(frozen=True)
class ObservedThreshold:
    """A community's belief over both levels, and how many observations of each sensor it rests on."""

    community_id: str
    at_risk: LevelBelief
    isolated: LevelBelief
    observations: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class TwinLevels:
    """The river twin's levels of one community (None: never within the levels it swept) and the lowest and highest
    levels it swept: a level equal to the highest means "at least this"; None means "below the lowest"."""

    at_risk_below_cm: float | None
    isolated_below_cm: float | None
    swept_low_cm: float
    swept_top_cm: float
    step_cm: float = 10.0

    def prior_of(self, level: str) -> tuple[float, bool]:
        """Where the prior of `level` is centred, and whether the twin only bounds it from below."""
        centre = getattr(self, f"{level}_below_cm")
        if centre is None:
            return self.swept_low_cm - self.step_cm, False
        return centre, centre >= self.swept_top_cm


@dataclass(frozen=True)
class LevelEvidence:
    """One level of one community: where the twin puts it, and the log-likelihood of its observations for each
    candidate [never, *levels]."""

    centre_cm: float
    at_least: bool
    loglik: list[float]


def candidate_levels(low_cm: float, high_cm: float, step_cm: float) -> tuple[float, ...]:
    """Every `step_cm` from `low_cm` rounded down to `high_cm` rounded up."""
    if step_cm <= 0 or high_cm < low_cm:
        raise ValueError(f"no levels between {low_cm} and {high_cm} every {step_cm}")
    first = math.floor(low_cm / step_cm)
    last = math.ceil(high_cm / step_cm)
    return tuple(round(k * step_cm, 1) for k in range(first, last + 1))


def prior(
    levels_cm: tuple[float, ...], centre_cm: float | None, sd_cm: float, *, at_least: bool = False
) -> list[float]:
    """The prior over [never, *levels]: a normal of `sd_cm` around `centre_cm` (None: a step below the lowest level,
    so mostly "never"), each candidate taking the mass of its half-step either side; the outer ones take the tails.
    `at_least`: the twin only knows the level is at least `centre_cm` (it already lost the route at the highest level it
    swept), so the mass below it is dropped."""
    step = levels_cm[1] - levels_cm[0] if len(levels_cm) > 1 else 10.0
    centre = levels_cm[0] - step if centre_cm is None else float(centre_cm)
    edges = [levels_cm[0] - step / 2, *(level + step / 2 for level in levels_cm)]
    cdf = [_normal_cdf((edge - centre) / sd_cm) for edge in edges]
    mass = [cdf[0], *(cdf[i + 1] - cdf[i] for i in range(len(levels_cm)))]
    mass[-1] += 1.0 - cdf[-1]
    if at_least and centre_cm is not None:
        mass[0] = 0.0
        for i, level in enumerate(levels_cm):
            if level < centre_cm:
                mass[i + 1] = 0.0
    total = sum(mass)
    if total <= 0:  # a centre far beyond the levels: all of it on the nearest candidate
        mass = [0.0] * len(mass)
        mass[-1 if centre > levels_cm[-1] else 0] = 1.0
        return mass
    return [m / total for m in mass]


def log_likelihood(
    levels_cm: tuple[float, ...],
    observations: list[Observation],
    level: str,
    error_rates: dict[str, float] = DEFAULT_ERROR_RATES,
) -> list[float]:
    """Log-likelihood of the observations for each candidate [never, *levels] of the `level` ("at_risk" or
    "isolated"). An observation at gauge level x shows the event (not connected, for at_risk; isolated, for isolated)
    exactly when x is at or below the threshold; it is read right with probability 1 - error of its sensor."""
    if level not in EVENTS:
        raise ValueError(f"level is one of {', '.join(EVENTS)}; got {level!r}")
    above = 0.0  # every observation with the threshold below its level ("never" for all of them)
    steps = []  # what each observation adds once the threshold reaches its level
    for obs in observations:
        error = float(error_rates[obs.sensor])
        if not 0 < error < 0.5:
            raise ValueError(f"the error rate of {obs.sensor} must be between 0 and 0.5, got {error}")
        agree, disagree = math.log1p(-error), math.log(error)
        seen = obs.status in EVENTS[level]
        above += disagree if seen else agree
        steps.append((obs.level_cm, (agree - disagree) if seen else (disagree - agree)))
    steps.sort()
    out, running, k = [above], above, 0
    for threshold in levels_cm:
        while k < len(steps) and steps[k][0] <= threshold:
            running += steps[k][1]
            k += 1
        out.append(running)
    return out


def belief(levels_cm: tuple[float, ...], prior_mass: list[float], loglik: list[float]) -> LevelBelief:
    """The posterior: the prior weighed by the likelihood, normalised."""
    top = max(loglik)
    weights = [p * math.exp(lik - top) for p, lik in zip(prior_mass, loglik, strict=True)]
    total = sum(weights)
    posterior = [w / total for w in weights] if total > 0 else list(prior_mass)
    return LevelBelief(tuple(levels_cm), posterior[0], tuple(posterior[1:]))


def log_evidence(prior_mass: list[float], loglik: list[float]) -> float:
    """Log of the probability of the observations under this prior (the marginal likelihood)."""
    top = max(loglik)
    total = sum(p * math.exp(lik - top) for p, lik in zip(prior_mass, loglik, strict=True))
    return top + math.log(total) if total > 0 else -math.inf


def choose_prior_sd(
    levels_cm: tuple[float, ...],
    cases: list[LevelEvidence],
    candidates: tuple[float, ...] = PRIOR_SD_CANDIDATES_CM,
    default: float = DEFAULT_PRIOR_SD_CM,
) -> float:
    """The spread of the prior that makes all the observations most likely (empirical Bayes); `default` when there is
    nothing to tell the candidates apart (no observation)."""
    if not any(any(case.loglik) for case in cases):
        return default
    scores = [
        sum(log_evidence(prior(levels_cm, c.centre_cm, sd, at_least=c.at_least), c.loglik) for c in cases)
        for sd in candidates
    ]
    best = max(scores)
    if best - min(scores) < 1e-9:
        return default
    return candidates[scores.index(best)]


def observed_thresholds(
    twin: dict[str, TwinLevels],
    observations: dict[str, list[Observation]],
    levels_cm: tuple[float, ...],
    *,
    error_rates: dict[str, float] = DEFAULT_ERROR_RATES,
    prior_sd_cm: float | None = None,
) -> tuple[dict[str, ObservedThreshold], float]:
    """Each community's belief over its two levels, and the prior spread used (`prior_sd_cm`, or the one learnt from
    the observations when it is None)."""
    cases: dict[tuple[str, str], LevelEvidence] = {}
    for cid, levels in twin.items():
        seen = observations.get(cid, [])
        for level in EVENTS:
            centre, at_least = levels.prior_of(level)
            cases[(cid, level)] = LevelEvidence(centre, at_least, log_likelihood(levels_cm, seen, level, error_rates))
    sd = prior_sd_cm if prior_sd_cm is not None else choose_prior_sd(levels_cm, list(cases.values()))
    out = {}
    for cid in twin:
        beliefs = {}
        for level in EVENTS:
            case = cases[(cid, level)]
            beliefs[level] = belief(
                levels_cm, prior(levels_cm, case.centre_cm, sd, at_least=case.at_least), case.loglik
            )
        counts = {sensor: 0 for sensor in SENSORS}
        for obs in observations.get(cid, []):
            counts[obs.sensor] += 1
        out[cid] = ObservedThreshold(cid, beliefs["at_risk"], beliefs["isolated"], counts)
    return out, sd


def medians(at_risk: LevelBelief, isolated: LevelBelief) -> tuple[float | None, float | None]:
    """The (at-risk, cut-off) levels to report: the medians of the two beliefs, the at-risk one never below the cut-off
    one (a community cut off is also at risk)."""
    risk, cut = at_risk.median, isolated.median
    if cut is not None and (risk is None or risk < cut):
        risk = cut
    return risk, cut


def held_out_levels(
    twin: dict[str, TwinLevels],
    observations: dict[str, list[Observation]],
    levels_cm: tuple[float, ...],
    *,
    error_rates: dict[str, float] = DEFAULT_ERROR_RATES,
    prior_sd_cm: float = DEFAULT_PRIOR_SD_CM,
) -> list[tuple[str, Observation, float | None, float | None]]:
    """For every observation of a community the twin has levels for: the (at-risk, cut-off) levels that all its other
    observations give (leave-one-out), to check the status they predict against the one observed without having seen
    it."""
    out = []
    for cid, seen in observations.items():
        if cid not in twin or not seen:
            continue
        each, totals, priors = {}, {}, {}
        for level in EVENTS:
            centre, at_least = twin[cid].prior_of(level)
            each[level] = [log_likelihood(levels_cm, [obs], level, error_rates) for obs in seen]
            totals[level] = log_likelihood(levels_cm, seen, level, error_rates)
            priors[level] = prior(levels_cm, centre, prior_sd_cm, at_least=at_least)
        for k, obs in enumerate(seen):
            rest = {
                level: belief(
                    levels_cm, priors[level], [t - e for t, e in zip(totals[level], each[level][k], strict=True)]
                )
                for level in EVENTS
            }
            out.append((cid, obs, *medians(rest["at_risk"], rest["isolated"])))
    return out


def _normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))
