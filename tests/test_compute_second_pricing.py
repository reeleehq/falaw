"""Per-compute-second pricing from fal's reported run time (falaw#144).

A ``per_compute_second`` model bills the runner's machine time, which only the
finished run knows (``Completed.metrics["inference_time"]``, recorded on the
outcome by falaw#127). A plan leaves it unknown; the run prices it, and the
artifact's stamp and the report's sums read the same number. Offline: the fal
client is a stub, the asset transport is ``conftest``'s fake.
"""

from __future__ import annotations

import sys
import types

import pytest

from falaw import CallPlan, Plan, execute_plan_isolated
from falaw.base import CostEstimate, ModelRecord
from falaw.cost import compute_time_cost_usd, estimate_call_cost

APP = "fal-ai/compute-billed"
RATE = 0.0005  # USD per compute second


@pytest.fixture(autouse=True)
def _compute_billed_model(monkeypatch):
    """A catalogue that also prices ``APP`` per compute second."""
    import falaw.registry as registry

    record = ModelRecord(
        id=APP,
        category="audio",
        cost_estimate=CostEstimate(kind="per_compute_second", amount=RATE),
    )
    real = registry.get_model
    monkeypatch.setattr(
        registry, "get_model", lambda id: record if id == APP else real(id)
    )
    return record


class _InProgress:
    def __init__(self, logs=()):
        self.logs = logs


class _Completed:
    def __init__(self, logs, metrics):
        self.logs, self.metrics = logs, metrics


def _install_fal(monkeypatch, metrics):
    calls = []

    def subscribe(application, *, arguments, with_logs, on_queue_update):
        calls.append(application)
        on_queue_update(_InProgress())
        on_queue_update(_Completed(logs=[], metrics=metrics))
        return {"audio": {"url": f"http://x/{arguments['prompt']}.wav"}}

    fake = types.SimpleNamespace(
        InProgress=_InProgress, Completed=_Completed, subscribe=subscribe
    )
    monkeypatch.setitem(sys.modules, "fal_client", fake)
    return calls


def _call(prompt="p") -> CallPlan:
    return CallPlan(
        tool="generate_audio",
        application=APP,
        arguments={"prompt": prompt},
        output_kind="audio",
        estimated_cost_usd=None,  # what a plan can say about machine time
    )


def test_a_plan_cannot_price_machine_time(_compute_billed_model):
    assert estimate_call_cost(_compute_billed_model) is None
    assert Plan(calls=(_call(),)).has_unknown_costs is True


def test_the_run_prices_it_from_the_reported_inference_time(monkeypatch):
    _install_fal(monkeypatch, {"inference_time": 4.0})
    report = execute_plan_isolated(Plan(calls=(_call(),)))
    outcome = report.outcomes[0]
    assert outcome.run_cost_usd == pytest.approx(4.0 * RATE)
    assert outcome.artifact.cost_usd == pytest.approx(4.0 * RATE)  # one rule
    assert report.estimated_spend_usd == pytest.approx(4.0 * RATE)
    assert report.has_unknown_costs is False


@pytest.mark.parametrize("metrics", [None, {}, {"inference_time": "4"}])
def test_no_usable_run_time_stays_unknown_never_free(monkeypatch, metrics):
    _install_fal(monkeypatch, metrics)
    report = execute_plan_isolated(Plan(calls=(_call(),)))
    assert report.outcomes[0].artifact.cost_usd is None
    assert report.has_unknown_costs is True
    assert report.estimated_spend_usd == 0.0


def test_a_cache_hit_bills_nothing(monkeypatch):
    calls = _install_fal(monkeypatch, {"inference_time": 4.0})
    plan = Plan(calls=(_call(),))
    execute_plan_isolated(plan)
    again = execute_plan_isolated(plan)
    assert calls == [APP]
    assert again.outcomes[0].cache_hit
    assert again.outcomes[0].artifact.cost_usd == 0.0
    assert again.has_unknown_costs is False


def test_a_dry_run_has_no_run_time_so_stays_unknown(monkeypatch):
    _install_fal(monkeypatch, {"inference_time": 4.0})
    report = execute_plan_isolated(Plan(calls=(_call(),)), dry_run=True)
    assert report.has_unknown_costs is True


def test_a_plan_time_estimate_wins_over_the_run_time():
    from falaw.outcomes import run_cost_usd

    priced = CallPlan(
        tool="t",
        application=APP,
        arguments={},
        output_kind="audio",
        estimated_cost_usd=0.02,
    )
    assert run_cost_usd(priced, cache_hit=False, inference_time_s=100.0) == 0.02


def test_only_a_per_compute_second_model_is_priced_from_run_time():
    assert compute_time_cost_usd(APP, inference_time_s=2.0) == pytest.approx(2 * RATE)
    assert compute_time_cost_usd(APP, inference_time_s=None) is None
    assert compute_time_cost_usd("fal-ai/flux/dev", inference_time_s=2.0) is None
    assert compute_time_cost_usd("fal-ai/not-catalogued", inference_time_s=2.0) is None


def test_a_failed_or_blocked_compute_second_call_is_unknown_never_free():
    from falaw.outcomes import CallOutcome

    failed = CallOutcome(index=0, call=_call(), status="failed", error=RuntimeError())
    blocked = CallOutcome(
        index=1, call=_call(), status="blocked", reason="upstream failed"
    )
    assert failed.run_cost_usd is None  # no run time reported
    assert blocked.run_cost_usd is None  # never ran
    timed = CallOutcome(
        index=0,
        call=_call(),
        status="failed",
        error=RuntimeError(),
        metrics={"inference_time": 2.0},
    )
    assert timed.run_cost_usd == pytest.approx(
        2.0 * RATE
    )  # a billed failure (falaw#153)


def test_an_uncached_run_re_prices_instead_of_hitting_the_cache(monkeypatch):
    _install_fal(monkeypatch, {"inference_time": 1.0})
    plan = Plan(calls=(_call("fresh"),))
    execute_plan_isolated(plan)
    again = execute_plan_isolated(plan, use_cache=False)
    assert again.outcomes[0].cache_hit is False
    assert again.estimated_spend_usd == pytest.approx(1.0 * RATE)


def _install_failing_fal(monkeypatch, metrics):
    def subscribe(application, *, arguments, with_logs, on_queue_update):
        on_queue_update(_InProgress())
        on_queue_update(_Completed(logs=[], metrics=metrics))
        raise RuntimeError("runner crashed after billing started")

    fake = types.SimpleNamespace(
        InProgress=_InProgress, Completed=_Completed, subscribe=subscribe
    )
    monkeypatch.setitem(sys.modules, "fal_client", fake)


def test_a_failed_run_keeps_the_run_time_fal_reported_and_prices_it(monkeypatch):
    _install_failing_fal(monkeypatch, {"inference_time": 3.0})
    report = execute_plan_isolated(Plan(calls=(_call("boom"),)))
    (outcome,) = report.outcomes
    assert outcome.status == "failed"
    assert outcome.metrics == {"inference_time": 3.0}
    assert outcome.run_cost_usd == pytest.approx(3.0 * RATE)
    assert report.has_unknown_costs is False
    # fal reported run time for it: evidence it ran, so the spend counts it
    assert report.estimated_spend_usd == pytest.approx(3.0 * RATE)


def test_a_failed_run_with_no_reported_metrics_stays_unknown(monkeypatch):
    _install_failing_fal(monkeypatch, None)
    report = execute_plan_isolated(Plan(calls=(_call("boom2"),)))
    (outcome,) = report.outcomes
    assert outcome.status == "failed" and outcome.metrics is None
    assert report.has_unknown_costs is True


def test_run_metrics_are_stored_with_the_cache_entry(monkeypatch):
    from falaw.cache import cache_get_metrics

    _install_fal(monkeypatch, {"inference_time": 2.5})
    execute_plan_isolated(Plan(calls=(_call("stored"),)))
    args = {"prompt": "stored"}
    assert cache_get_metrics(APP, args) == {"inference_time": 2.5}
    assert cache_get_metrics(APP, {"prompt": "never-ran"}) is None


def test_a_shared_exception_instance_does_not_leak_metrics_between_calls(monkeypatch):
    shared = RuntimeError("one object, raised twice")
    runs = iter([{"inference_time": 9.0}, None])

    def subscribe(application, *, arguments, with_logs, on_queue_update):
        metrics = next(runs)
        on_queue_update(_InProgress())
        if metrics:
            on_queue_update(_Completed(logs=[], metrics=metrics))
        raise shared

    monkeypatch.setitem(
        sys.modules,
        "fal_client",
        types.SimpleNamespace(
            InProgress=_InProgress, Completed=_Completed, subscribe=subscribe
        ),
    )
    report = execute_plan_isolated(Plan(calls=(_call("a"), _call("b"))))
    first, second = report.outcomes
    assert first.metrics == {"inference_time": 9.0}
    assert second.metrics is None  # not the first call's 9.0 s
    assert not hasattr(shared, "falaw_run_metrics")


def test_a_failed_conversion_of_a_paid_response_keeps_the_run_time(monkeypatch):
    _install_fal(monkeypatch, {"inference_time": 4.0})
    import falaw.plan as plan_mod

    def boom(raw, call):
        raise ValueError("cannot convert")

    monkeypatch.setattr(plan_mod, "_stamp_observed_cost", lambda *a, **k: boom(*a))
    report = execute_plan_isolated(Plan(calls=(_call("conv"),)))
    (outcome,) = report.outcomes
    assert outcome.status == "failed" and isinstance(outcome.error, ValueError)
    assert outcome.metrics == {"inference_time": 4.0}


def test_non_finite_run_metrics_do_not_stop_the_cache_write():
    from falaw.cache import cache_get_metrics, cache_put

    cache_put(
        APP, {"prompt": "nan"}, {"ok": 1}, metrics={"inference_time": float("nan")}
    )
    got = cache_get_metrics(APP, {"prompt": "nan"})
    assert got is not None and got["inference_time"] != got["inference_time"]


# --- the seam (falaw#174): one rule for plan, run and reprice -----------------


def test_compute_seconds_hint_prices_through_the_one_estimator(_compute_billed_model):
    assert estimate_call_cost(
        _compute_billed_model, count=2, compute_seconds=40
    ) == pytest.approx(2 * 40 * RATE)
    assert estimate_call_cost(_compute_billed_model, compute_seconds=None) is None
    assert compute_time_cost_usd(APP, inference_time_s=40) == pytest.approx(40 * RATE)


def test_a_run_priced_from_run_time_carries_a_basis_that_re_quotes(
    _compute_billed_model, monkeypatch
):
    import falaw.reprice as reprice
    from falaw.outcomes import CallOutcome, run_cost_basis

    monkeypatch.setattr(reprice, "get_model", lambda _id: _compute_billed_model)
    call = _call()
    basis = run_cost_basis(call, cache_hit=False, inference_time_s=4.0)
    assert basis.quantities == {"compute_seconds": 4.0}
    outcome = CallOutcome(
        index=0, call=call, status="failed", error=RuntimeError("x"), metrics={"inference_time": 4.0}
    )
    assert outcome.run_cost_basis == basis
    # the basis re-quotes *that run* at today's rate; it is an observation, never
    # a future call's estimated_cost_usd (falaw#181)
    assert reprice.DFLT_PRICERS[basis.pricer].quote(basis) == outcome.run_cost_usd


def test_no_run_basis_for_a_hit_an_estimate_or_a_model_not_priced_that_way():
    from dataclasses import replace

    from falaw.outcomes import run_cost_basis

    assert run_cost_basis(_call(), cache_hit=True, inference_time_s=4.0) is None
    assert run_cost_basis(_call(), cache_hit=False, inference_time_s=None) is None
    priced = replace(_call(), estimated_cost_usd=0.02)
    assert run_cost_basis(priced, cache_hit=False, inference_time_s=4.0) is None
    other = replace(_call(), application="fal-ai/flux/dev")
    assert run_cost_basis(other, cache_hit=False, inference_time_s=4.0) is None


def test_a_run_on_another_backend_is_not_priced_at_fals_rate(_compute_billed_model):
    from dataclasses import replace

    from falaw.outcomes import run_cost_basis, run_cost_usd

    local = replace(_call(), backend="comfyui")
    assert run_cost_usd(local, cache_hit=False, inference_time_s=10.0) is None
    assert run_cost_basis(local, cache_hit=False, inference_time_s=10.0) is None


@pytest.mark.parametrize("bad", [-5.0, float("nan"), float("inf"), "40", "", True])
def test_a_bad_compute_seconds_hint_is_unknown_not_a_price(_compute_billed_model, bad):
    assert estimate_call_cost(_compute_billed_model, compute_seconds=bad) is None


@pytest.mark.parametrize("quote", [-0.0025, float("nan"), float("inf")])
def test_a_bad_quote_is_one_unknown_row_not_an_aborted_reprice(
    _compute_billed_model, monkeypatch, quote
):
    from dataclasses import replace

    import falaw.reprice as reprice
    from falaw import reprice_plan
    from falaw.reprice import Pricer

    monkeypatch.setattr(reprice, "get_model", lambda _id: _compute_billed_model)
    basis = reprice.catalogue_cost_basis(APP, compute_seconds=4.0)
    bad = Pricer(quote=lambda b: quote, table=basis.table)
    good_call = replace(_call(), estimated_cost_usd=0.002, cost_basis=basis)
    out = reprice_plan(
        Plan(calls=(good_call,)), pricers={basis.pricer: bad}
    )
    assert out.calls[0].status == "unknown"


def _broken_converter(raw, call):
    raise OSError("fetching the result's file failed")


@pytest.mark.parametrize("metrics", [{"inference_time": 2.0}, None])
def test_a_priced_call_that_completed_and_then_failed_counts_at_its_estimate(monkeypatch, metrics):
    """fal finished the run (so it billed), and fetching the result failed: the spend
    must count it, with or without metrics; it used to read $0 and not unknown."""
    from dataclasses import replace

    _install_fal(monkeypatch, metrics)
    priced = replace(_call("billed"), estimated_cost_usd=0.04)
    report = execute_plan_isolated(Plan(calls=(priced,)), artifact_converter=_broken_converter)
    (outcome,) = report.outcomes
    assert outcome.status == "failed" and outcome.completed is True
    assert report.estimated_spend_usd == pytest.approx(0.04)
    assert report.has_unknown_costs is False


def test_a_priced_call_that_raised_before_completing_is_not_counted(monkeypatch):
    """An error event's metrics on a priced call are not proof it billed."""
    from dataclasses import replace

    _install_failing_fal(monkeypatch, {"inference_time": 3.0})
    priced = replace(_call("raised"), estimated_cost_usd=0.04)
    report = execute_plan_isolated(Plan(calls=(priced,)))
    (outcome,) = report.outcomes
    assert outcome.status == "failed" and outcome.completed is False
    assert report.estimated_spend_usd == 0.0
