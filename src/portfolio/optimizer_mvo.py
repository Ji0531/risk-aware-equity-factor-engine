"""Constrained mean-variance optimizer for Week 6.

The optimizer is intentionally conservative. It uses a cross-sectional signal as a
small expected-return proxy, a shrinkage covariance estimate for risk, and hard
long-only/position/turnover/sector constraints when feasible. If the convex
program cannot be solved, the function falls back to the Week 4 rank-weighted
projection and records the fallback in diagnostics.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import sqrt
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

from src.portfolio.baseline import rank_weight_long_only
from src.portfolio.weights import project_long_only_with_cap

OPTIMAL_STATUSES = {"optimal", "optimal_inaccurate"}
TRADING_DAYS_PER_YEAR = 252


@dataclass(frozen=True)
class MVOConfig:
    """Configuration for the constrained long-only MVO program."""

    min_weight: float = 0.0
    max_weight: float = 0.03
    max_turnover: float = 0.35
    risk_aversion: float = 8.0
    alpha_scale_annual: float = 0.03
    turnover_penalty: float = 0.0005
    sector_active_tolerance: float = 0.05
    sector_penalty: float = 1.0
    beta_target: float = 1.0
    beta_tolerance: float = 0.10
    beta_penalty: float = 0.0001
    beta_hard_constraint: bool = False
    adv_participation_cap: float | None = 0.05
    starting_value: float = 10_000_000.0
    covariance_estimator: str = "ledoit_wolf"
    covariance_ridge: float = 1e-6
    min_obs: int = 126
    fallback_enabled: bool = True
    fallback_min_names: int = 10
    solver_sequence: tuple[str, ...] = ("CLARABEL", "OSQP", "SCS")
    force_fallback: bool = False


@dataclass(frozen=True)
class OptimizationDiagnostics:
    """Audit fields saved for every rebalance date."""

    solver_status: str
    solve_success: bool
    used_fallback: bool
    objective_value: float
    n_assets: int
    n_names: int
    fully_invested_error: float
    max_weight_breach: float
    min_weight_breach: float
    turnover_one_way: float
    expected_alpha_annualized: float
    ex_ante_vol_annualized: float
    beta: float
    beta_deviation: float
    max_sector_active_abs: float
    max_adv_participation: float
    adv_breach_count: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def parse_mvo_config(raw: dict | None) -> MVOConfig:
    """Parse a nested optimizer YAML dictionary into :class:`MVOConfig`."""
    raw = raw or {}
    mvo = raw.get("mvo", raw)
    constraints = raw.get("constraints", {})
    covariance = raw.get("covariance", {})
    solvers = mvo.get("solver_sequence", raw.get("solver_sequence", MVOConfig.solver_sequence))
    solver_sequence = tuple(s.strip() for s in solvers.split(",") if s.strip()) if isinstance(solvers, str) else tuple(str(s) for s in solvers)

    return MVOConfig(
        min_weight=float(constraints.get("min_weight", mvo.get("min_weight", 0.0))),
        max_weight=float(constraints.get("max_weight", mvo.get("max_weight", 0.03))),
        max_turnover=float(constraints.get("max_turnover", mvo.get("max_turnover", 0.35))),
        risk_aversion=float(mvo.get("risk_aversion", 8.0)),
        alpha_scale_annual=float(mvo.get("alpha_scale_annual", 0.03)),
        turnover_penalty=float(mvo.get("turnover_penalty", 0.0005)),
        sector_active_tolerance=float(constraints.get("max_sector_active", mvo.get("sector_active_tolerance", 0.05))),
        sector_penalty=float(mvo.get("sector_penalty", 1.0)),
        beta_target=float(constraints.get("beta_target", mvo.get("beta_target", 1.0))),
        beta_tolerance=float(constraints.get("beta_tolerance", mvo.get("beta_tolerance", 0.10))),
        beta_penalty=float(mvo.get("beta_penalty", 0.0001)),
        beta_hard_constraint=bool(constraints.get("beta_hard_constraint", mvo.get("beta_hard_constraint", False))),
        adv_participation_cap=float(constraints.get("adv_participation_cap", mvo.get("adv_participation_cap", 0.05))) if constraints.get("adv_participation_cap", mvo.get("adv_participation_cap", 0.05)) is not None else None,
        starting_value=float(raw.get("week6", {}).get("starting_value", raw.get("starting_value", mvo.get("starting_value", 10_000_000.0)))),
        covariance_estimator=str(covariance.get("estimator", mvo.get("covariance_estimator", "ledoit_wolf"))),
        covariance_ridge=float(covariance.get("ridge", mvo.get("covariance_ridge", 1e-6))),
        min_obs=int(covariance.get("min_obs", mvo.get("min_obs", 126))),
        fallback_enabled=bool(mvo.get("fallback_enabled", True)),
        fallback_min_names=int(mvo.get("fallback_min_names", 10)),
        solver_sequence=solver_sequence,
        force_fallback=bool(mvo.get("force_fallback", False)),
    )


def _clean_scores(signal_scores: pd.Series) -> pd.Series:
    scores = pd.Series(signal_scores, copy=True).astype(float)
    scores = scores.replace([np.inf, -np.inf], np.nan).dropna()
    scores.index = scores.index.astype(str)
    return scores


def _clean_returns(returns_window: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    returns = returns_window.copy()
    returns.columns = returns.columns.astype(str)
    columns = [str(c) for c in columns if str(c) in returns.columns]
    out = returns.loc[:, columns].replace([np.inf, -np.inf], np.nan)
    out = out.dropna(how="all").fillna(0.0).astype(float)
    return out


def estimate_covariance_matrix(returns_window: pd.DataFrame, config: MVOConfig | None = None) -> pd.DataFrame:
    """Estimate a positive semi-definite daily covariance matrix."""
    cfg = config or MVOConfig()
    returns = returns_window.replace([np.inf, -np.inf], np.nan).fillna(0.0).astype(float)
    if returns.empty:
        raise ValueError("returns_window is empty")
    if len(returns) >= max(2, cfg.min_obs) and returns.shape[1] > 1 and cfg.covariance_estimator == "ledoit_wolf":
        cov = LedoitWolf().fit(returns.to_numpy(dtype=float)).covariance_
    else:
        cov = np.atleast_2d(np.cov(returns.to_numpy(dtype=float), rowvar=False, ddof=1))
    cov = np.asarray(cov, dtype=float)
    cov = 0.5 * (cov + cov.T)
    cov += np.eye(cov.shape[0]) * cfg.covariance_ridge
    return pd.DataFrame(cov, index=returns.columns, columns=returns.columns)


def estimate_beta_vector(returns_window: pd.DataFrame) -> pd.Series:
    """Estimate simple beta to an equal-weight universe proxy using the return window."""
    returns = returns_window.replace([np.inf, -np.inf], np.nan).fillna(0.0).astype(float)
    if returns.empty:
        return pd.Series(dtype=float)
    market = returns.mean(axis=1)
    market_var = float(market.var(ddof=1))
    if market_var <= 0 or np.isnan(market_var):
        return pd.Series(1.0, index=returns.columns, dtype=float)
    betas = {col: float(np.cov(returns[col], market, ddof=1)[0, 1]) / market_var for col in returns.columns}
    return pd.Series(betas, dtype=float).replace([np.inf, -np.inf], np.nan).fillna(1.0).clip(lower=-1.0, upper=3.0)


def _sector_matrix(sectors: pd.Series | None, names: list[str]) -> tuple[np.ndarray, np.ndarray, list[str]]:
    if sectors is None or len(names) == 0:
        return np.zeros((0, len(names))), np.zeros(0), []
    sec = pd.Series(sectors, copy=False)
    sec.index = sec.index.astype(str)
    sec = sec.reindex(names).fillna("Unknown").astype(str)
    labels = sorted(sec.unique())
    mat = np.zeros((len(labels), len(names)), dtype=float)
    for i, label in enumerate(labels):
        mat[i, :] = (sec.to_numpy() == label).astype(float)
    benchmark = mat @ np.repeat(1.0 / len(names), len(names))
    return mat, benchmark, labels


def _fallback_weights(scores: pd.Series, config: MVOConfig) -> pd.Series:
    required_names = max(config.fallback_min_names, int(np.ceil(1.0 / config.max_weight)))
    return rank_weight_long_only(scores, max_weight=config.max_weight, bottom_quantile_zero_weight=False, min_names=required_names)


def _diagnostics(
    weights: pd.Series,
    previous_weights: pd.Series,
    cov: pd.DataFrame,
    mu_daily: pd.Series,
    beta_vector: pd.Series,
    rolling_adv: pd.Series | None,
    sector_matrix: np.ndarray,
    benchmark_sector: np.ndarray,
    *,
    solver_status: str,
    solve_success: bool,
    used_fallback: bool,
    objective_value: float,
    config: MVOConfig,
) -> OptimizationDiagnostics:
    all_names = previous_weights.index.union(weights.index)
    prev = previous_weights.reindex(all_names).fillna(0.0)
    targ = weights.reindex(all_names).fillna(0.0)
    turnover_one_way = 0.5 * float((targ - prev).abs().sum())
    w_vec = weights.reindex(cov.index).fillna(0.0).to_numpy(dtype=float)
    cov_arr = cov.to_numpy(dtype=float)
    variance = float(w_vec @ cov_arr @ w_vec)
    ex_ante_vol = sqrt(max(variance, 0.0) * TRADING_DAYS_PER_YEAR)
    expected_alpha = float((mu_daily.reindex(cov.index).fillna(0.0).to_numpy(dtype=float) @ w_vec) * TRADING_DAYS_PER_YEAR)
    beta_series = beta_vector.reindex(weights.index).fillna(1.0)
    beta = float((weights * beta_series).sum()) if not weights.empty else float("nan")
    sector_active = float("nan")
    if sector_matrix.size > 0 and len(weights) == sector_matrix.shape[1]:
        sector_active_vec = sector_matrix @ weights.to_numpy(dtype=float) - benchmark_sector
        sector_active = float(np.max(np.abs(sector_active_vec))) if len(sector_active_vec) else 0.0
    max_adv_participation = float("nan")
    adv_breach_count = 0
    if rolling_adv is not None and float(previous_weights.abs().sum()) > 0:
        adv = rolling_adv.copy()
        adv.index = adv.index.astype(str)
        adv = adv.reindex(all_names).astype(float).replace([np.inf, -np.inf], np.nan)
        valid = adv > 0
        if bool(valid.any()):
            participation = pd.Series(np.nan, index=all_names, dtype=float)
            participation.loc[valid] = (targ - prev).abs().loc[valid] * config.starting_value / adv.loc[valid]
            if not participation.dropna().empty:
                max_adv_participation = float(participation.max())
                if config.adv_participation_cap is not None:
                    adv_breach_count = int((participation > float(config.adv_participation_cap) + 1e-12).sum())
    return OptimizationDiagnostics(
        solver_status=solver_status,
        solve_success=bool(solve_success),
        used_fallback=bool(used_fallback),
        objective_value=float(objective_value) if objective_value is not None else float("nan"),
        n_assets=int(len(cov.index)),
        n_names=int((weights > 1e-12).sum()),
        fully_invested_error=abs(float(weights.sum()) - 1.0),
        max_weight_breach=max(0.0, float(weights.max()) - config.max_weight) if not weights.empty else float("nan"),
        min_weight_breach=max(0.0, config.min_weight - float(weights.min())) if not weights.empty else float("nan"),
        turnover_one_way=turnover_one_way,
        expected_alpha_annualized=expected_alpha,
        ex_ante_vol_annualized=ex_ante_vol,
        beta=beta,
        beta_deviation=abs(beta - config.beta_target) if not np.isnan(beta) else float("nan"),
        max_sector_active_abs=sector_active,
        max_adv_participation=max_adv_participation,
        adv_breach_count=adv_breach_count,
    )


def solve_constrained_mvo(
    signal_scores: pd.Series,
    returns_window: pd.DataFrame,
    previous_weights: pd.Series | None = None,
    sectors: pd.Series | None = None,
    rolling_adv: pd.Series | None = None,
    config: MVOConfig | None = None,
) -> tuple[pd.Series, OptimizationDiagnostics]:
    """Solve the constrained long-only MVO allocation for one rebalance date."""
    cfg = config or MVOConfig()
    scores = _clean_scores(signal_scores)
    if scores.empty:
        raise ValueError("signal_scores has no non-null values")
    returns = _clean_returns(returns_window, scores.index)
    scores = scores.reindex([name for name in scores.index if name in returns.columns]).dropna()
    returns = returns.loc[:, scores.index]
    if returns.empty or len(returns.columns) == 0:
        raise ValueError("returns_window has no columns overlapping signal_scores")
    if len(scores) * cfg.max_weight < 1.0 - 1e-10:
        raise ValueError("not enough eligible names to satisfy max_weight cap")

    previous = previous_weights if previous_weights is not None else pd.Series(dtype=float)
    previous = pd.Series(previous, copy=True).astype(float)
    previous.index = previous.index.astype(str)
    previous = previous.reindex(scores.index).fillna(0.0)

    cov = estimate_covariance_matrix(returns, cfg)
    beta_vector = estimate_beta_vector(returns).reindex(scores.index).fillna(1.0)
    centered_scores = scores - float(scores.mean())
    if float(centered_scores.std(ddof=0)) > 0:
        centered_scores = centered_scores / float(centered_scores.std(ddof=0))
    centered_scores = centered_scores.clip(lower=-3.0, upper=3.0)
    mu_daily = centered_scores * (cfg.alpha_scale_annual / TRADING_DAYS_PER_YEAR)
    sector_mat, benchmark_sector, _ = _sector_matrix(sectors, list(scores.index))

    if cfg.force_fallback:
        weights = _fallback_weights(scores, cfg)
        return weights, _diagnostics(weights, previous, cov, mu_daily, beta_vector, rolling_adv, sector_mat, benchmark_sector, solver_status="forced_fallback", solve_success=False, used_fallback=True, objective_value=float("nan"), config=cfg)

    try:
        import cvxpy as cp
    except Exception as exc:  # pragma: no cover
        if not cfg.fallback_enabled:
            raise ImportError("cvxpy is required for constrained MVO and fallback is disabled") from exc
        weights = _fallback_weights(scores, cfg)
        return weights, _diagnostics(weights, previous, cov, mu_daily, beta_vector, rolling_adv, sector_mat, benchmark_sector, solver_status="cvxpy_unavailable_fallback", solve_success=False, used_fallback=True, objective_value=float("nan"), config=cfg)

    n = len(scores)
    w = cp.Variable(n)
    cov_arr = cov.to_numpy(dtype=float)
    cov_arr = 0.5 * (cov_arr + cov_arr.T)
    mu_arr = mu_daily.reindex(scores.index).fillna(0.0).to_numpy(dtype=float)
    prev_arr = previous.reindex(scores.index).fillna(0.0).to_numpy(dtype=float)
    beta_arr = beta_vector.reindex(scores.index).fillna(1.0).to_numpy(dtype=float)

    objective_terms = [0.5 * cfg.risk_aversion * cp.quad_form(w, cp.psd_wrap(cov_arr)), -mu_arr @ w]
    if float(previous.abs().sum()) > 0:
        objective_terms.append(cfg.turnover_penalty * cp.norm1(w - prev_arr))
    if sector_mat.size > 0:
        objective_terms.append(cfg.sector_penalty * cp.sum_squares(sector_mat @ w - benchmark_sector))
    if cfg.beta_penalty > 0:
        objective_terms.append(cfg.beta_penalty * cp.square(beta_arr @ w - cfg.beta_target))

    constraints = [cp.sum(w) == 1.0, w >= cfg.min_weight, w <= cfg.max_weight]
    if float(previous.abs().sum()) > 0:
        constraints.append(0.5 * cp.norm1(w - prev_arr) <= cfg.max_turnover)
    if sector_mat.size > 0 and cfg.sector_active_tolerance >= 0:
        active_sector = sector_mat @ w - benchmark_sector
        constraints.extend([active_sector <= cfg.sector_active_tolerance, active_sector >= -cfg.sector_active_tolerance])
    if cfg.beta_hard_constraint:
        constraints.extend([beta_arr @ w <= cfg.beta_target + cfg.beta_tolerance, beta_arr @ w >= cfg.beta_target - cfg.beta_tolerance])
    if cfg.adv_participation_cap is not None and rolling_adv is not None and float(previous.abs().sum()) > 0:
        adv = rolling_adv.copy()
        adv.index = adv.index.astype(str)
        adv = adv.reindex(scores.index).astype(float).replace([np.inf, -np.inf], np.nan)
        valid = (adv > 0).to_numpy()
        if bool(valid.any()):
            max_delta = adv.loc[valid].to_numpy(dtype=float) * float(cfg.adv_participation_cap) / max(float(cfg.starting_value), 1.0)
            idx = np.where(valid)[0]
            constraints.append(w[idx] - prev_arr[idx] <= max_delta)
            constraints.append(prev_arr[idx] - w[idx] <= max_delta)

    problem = cp.Problem(cp.Minimize(sum(objective_terms)), constraints)
    solver_status = "not_solved"
    objective_value = float("nan")
    for solver in cfg.solver_sequence:
        if solver not in cp.installed_solvers():
            continue
        try:
            problem.solve(solver=solver, verbose=False)
            solver_status = str(problem.status)
            objective_value = float(problem.value) if problem.value is not None else float("nan")
            if solver_status in OPTIMAL_STATUSES and w.value is not None:
                break
        except Exception as exc:  # pragma: no cover
            solver_status = f"{solver}_error:{type(exc).__name__}"

    solve_success = solver_status in OPTIMAL_STATUSES and w.value is not None
    used_fallback = False
    if solve_success:
        weights = pd.Series(np.asarray(w.value).reshape(-1), index=scores.index, dtype=float).clip(lower=0.0)
        if float(weights.sum()) <= 0:
            solve_success = False
        else:
            weights = weights / float(weights.sum())
            if float(weights.max()) > cfg.max_weight + 1e-7 or abs(float(weights.sum()) - 1.0) > 1e-7:
                weights = project_long_only_with_cap(weights, max_weight=cfg.max_weight, min_weight=cfg.min_weight)
    if not solve_success:
        if not cfg.fallback_enabled:
            raise RuntimeError(f"MVO solve failed with status {solver_status}")
        weights = _fallback_weights(scores, cfg)
        used_fallback = True

    diagnostics = _diagnostics(weights, previous, cov, mu_daily, beta_vector, rolling_adv, sector_mat, benchmark_sector, solver_status=solver_status, solve_success=solve_success, used_fallback=used_fallback, objective_value=objective_value, config=cfg)
    return weights[weights > 1e-12], diagnostics


def optimizer_acceptance_summary(diagnostics: pd.DataFrame, min_solver_success_rate: float = 0.95) -> pd.DataFrame:
    """Summarize optimizer pass/fail gates by strategy."""
    if diagnostics.empty:
        return pd.DataFrame()
    rows = []
    for strategy, group in diagnostics.groupby("strategy"):
        success_rate = float(group["solve_success"].mean()) if "solve_success" in group else 0.0
        fallback_rate = float(group["used_fallback"].mean()) if "used_fallback" in group else 1.0
        rows.append({
            "strategy": strategy,
            "n_rebalances": int(len(group)),
            "solver_success_rate": success_rate,
            "fallback_rate": fallback_rate,
            "max_fully_invested_error": float(group["fully_invested_error"].max()),
            "max_weight_breach": float(group["max_weight_breach"].max()),
            "max_turnover_one_way": float(group["turnover_one_way"].max()),
            "mean_ex_ante_vol_annualized": float(group["ex_ante_vol_annualized"].mean()),
            "max_adv_participation": float(group["max_adv_participation"].max()) if "max_adv_participation" in group else float("nan"),
            "adv_breach_count": int(group["adv_breach_count"].sum()) if "adv_breach_count" in group else 0,
            "passed": bool(success_rate >= min_solver_success_rate and group["max_weight_breach"].max() <= 1e-6),
        })
    return pd.DataFrame(rows).sort_values("strategy").reset_index(drop=True)
