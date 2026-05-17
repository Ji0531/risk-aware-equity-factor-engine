from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.portfolio.optimizer_mvo import (
    MVOConfig,
    estimate_beta_vector,
    estimate_covariance_matrix,
    optimizer_acceptance_summary,
    solve_constrained_mvo,
)
from src.backtest.optimized_engine import strategy_specs_from_optimizer_config, parse_backtest_config


def _synthetic_returns(n_days: int = 160, n_assets: int = 4) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    base = rng.normal(0.0005, 0.01, size=(n_days, 1))
    noise = rng.normal(0.0, 0.006, size=(n_days, n_assets))
    data = base + noise
    cols = [f"US:T{i}" for i in range(n_assets)]
    return pd.DataFrame(data, columns=cols)


def test_ledoit_wolf_covariance_is_square_and_psd() -> None:
    returns = _synthetic_returns()
    cfg = MVOConfig(max_weight=0.40, min_obs=50)
    cov = estimate_covariance_matrix(returns, cfg)
    assert cov.shape == (4, 4)
    eigvals = np.linalg.eigvalsh(cov.to_numpy())
    assert eigvals.min() >= -1e-10


def test_beta_vector_defaults_to_reasonable_values() -> None:
    returns = _synthetic_returns()
    beta = estimate_beta_vector(returns)
    assert set(beta.index) == set(returns.columns)
    assert beta.notna().all()
    assert beta.between(-1.0, 3.0).all()


def test_constrained_mvo_solves_when_cvxpy_available() -> None:
    pytest.importorskip("cvxpy")
    returns = _synthetic_returns()
    scores = pd.Series([1.0, 0.5, -0.2, -1.0], index=returns.columns)
    sectors = pd.Series(["A", "A", "B", "B"], index=returns.columns)
    cfg = MVOConfig(
        max_weight=0.40,
        max_turnover=1.0,
        min_obs=50,
        sector_active_tolerance=0.50,
        fallback_min_names=3,
        solver_sequence=("CLARABEL", "OSQP", "SCS"),
    )
    weights, diagnostics = solve_constrained_mvo(scores, returns, sectors=sectors, config=cfg)
    assert abs(weights.sum() - 1.0) < 1e-6
    assert weights.max() <= cfg.max_weight + 1e-6
    assert diagnostics.solve_success
    assert not diagnostics.used_fallback
    assert diagnostics.fully_invested_error < 1e-6


def test_forced_fallback_is_logged() -> None:
    returns = _synthetic_returns()
    scores = pd.Series([1.0, 0.5, -0.2, -1.0], index=returns.columns)
    cfg = MVOConfig(max_weight=0.40, force_fallback=True, fallback_min_names=3, min_obs=50)
    weights, diagnostics = solve_constrained_mvo(scores, returns, config=cfg)
    assert abs(weights.sum() - 1.0) < 1e-6
    assert diagnostics.used_fallback
    assert diagnostics.solver_status == "forced_fallback"


def test_optimizer_acceptance_summary_flags_pass_and_fail() -> None:
    diagnostics = pd.DataFrame(
        {
            "strategy": ["a", "a", "b", "b"],
            "solve_success": [True, True, True, False],
            "used_fallback": [False, False, False, True],
            "fully_invested_error": [0.0, 0.0, 0.0, 0.0],
            "max_weight_breach": [0.0, 0.0, 0.0, 0.0],
            "turnover_one_way": [0.1, 0.2, 0.1, 0.2],
            "ex_ante_vol_annualized": [0.15, 0.16, 0.17, 0.18],
        }
    )
    summary = optimizer_acceptance_summary(diagnostics, min_solver_success_rate=0.95)
    assert bool(summary.loc[summary["strategy"] == "a", "passed"].iloc[0])
    assert not bool(summary.loc[summary["strategy"] == "b", "passed"].iloc[0])


def test_week6_config_parsers() -> None:
    raw = {
        "week6": {
            "run_id_prefix": "week6",
            "starting_value": 123.0,
            "strategies": [{"name": "mvo_x", "signal": "momentum_z"}],
        },
        "acceptance_gate": {"min_solver_success_rate": 0.95},
    }
    specs = strategy_specs_from_optimizer_config(raw)
    cfg = parse_backtest_config(raw)
    assert specs[0].name == "mvo_x"
    assert specs[0].signal == "momentum_z"
    assert cfg.starting_value == 123.0


def test_adv_participation_constraint_is_reported() -> None:
    pytest.importorskip("cvxpy")
    returns = _synthetic_returns(n_days=160, n_assets=4)
    scores = pd.Series([1.0, 0.5, -0.2, -1.0], index=returns.columns)
    previous = pd.Series(0.25, index=returns.columns)
    adv = pd.Series(1_000_000_000.0, index=returns.columns)
    cfg = MVOConfig(max_weight=0.40, max_turnover=1.0, min_obs=50, fallback_min_names=3, adv_participation_cap=0.05, starting_value=10_000_000.0)
    weights, diagnostics = solve_constrained_mvo(scores, returns, previous_weights=previous, rolling_adv=adv, config=cfg)
    assert abs(weights.sum() - 1.0) < 1e-6
    assert diagnostics.adv_breach_count == 0
    assert diagnostics.max_adv_participation <= 0.05 + 1e-6
