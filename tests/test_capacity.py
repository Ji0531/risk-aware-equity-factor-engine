from src.execution.capacity import capacity_curve


def test_capacity_curve_net_alpha_declines_with_aum_when_impact_scales():
    curve = capacity_curve(
        aum_grid=[1_000_000, 10_000_000, 100_000_000],
        gross_alpha_bps=300,
        linear_bps=20,
        spread_bps=20,
        impact_bps_at_10m=25,
    )
    assert curve["net_alpha_bps"].iloc[-1] < curve["net_alpha_bps"].iloc[0]
