"""Experimental context admission and probability scenarios; no fitted map model."""
from datetime import datetime
import math

STAGES = {'before_draft': 0, 'after_map_reveal': 1, 'after_draft': 2}


def _aware_time(value):
    dt = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError('Timezone-aware information time required')
    return dt


def admit_map_context(observation, *, fixture_id, game_number, forecast_stage, cutoff):
    """Fixture-level map observation only; announcement metadata cannot stand in for it."""
    if forecast_stage not in STAGES:
        return False, 'unknown_forecast_stage'
    if STAGES[forecast_stage] < STAGES['after_map_reveal']:
        return False, 'map_not_available_at_forecast_stage'
    if observation.get('grade') != 'primary_fixture_observation':
        return False, 'requires_fixture_observation_not_general_announcement'
    if observation.get('fixture_id') != fixture_id or str(observation.get('game_number')) != str(game_number):
        return False, 'wrong_fixture_or_game'
    if not observation.get('variant') or not str(observation.get('source_url','')).startswith('https://'):
        return False, 'missing_variant_or_source'
    try:
        known, forecast = _aware_time(observation.get('known_at_utc','')), _aware_time(cutoff)
    except (TypeError, ValueError):
        return False, 'missing_or_invalid_information_time'
    if known > forecast:
        return False, 'information_arrived_after_forecast'
    return True, 'eligible_for_reviewed_context_only'


def map_scenario_summary(probabilities, weights=None):
    """Law-of-total-probability helper, not estimated win odds or learned effects.

    Inputs must cover the same possible states. Supplied weights are assumptions;
    random selection does not establish uniform odds. Without weights return bounds.
    """
    if not probabilities:
        raise ValueError('At least one conditional probability required')
    p = dict(probabilities)
    if any(not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 for v in p.values()):
        raise ValueError('Probabilities must be finite and between zero and one')
    result = dict(minimum=min(p.values()), maximum=max(p.values()),
                  weighted_probability=None, interpretation='conditional_scenario_bounds_only')
    if weights is None:
        return result
    if set(weights) != set(p):
        raise ValueError('Weights must cover exactly the supplied states')
    if any(not isinstance(w, (int, float)) or not math.isfinite(w) or w < 0 for w in weights.values()):
        raise ValueError('Weights must be finite and nonnegative')
    if not math.isclose(math.fsum(weights.values()), 1., abs_tol=1e-9, rel_tol=0):
        raise ValueError('Weights must sum to one; no silent renormalization')
    result.update(weighted_probability=math.fsum(weights[k]*p[k] for k in p),
                  interpretation='scenario_mixture_under_supplied_weights')
    return result
