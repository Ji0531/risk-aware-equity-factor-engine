"""Optional HMM diagnostic placeholder for Week 8.

The core project uses a rule-based regime overlay.  A true hidden Markov model is
kept as a stretch diagnostic because regime timing is easy to overfit.  This
module provides an explicit disabled-state report so the pipeline can document
that HMM timing was not used for alpha.
"""

from __future__ import annotations

import pandas as pd


def hmm_disabled_report(reason: str = "HMM disabled in core scope; rule-based overlay is primary") -> pd.DataFrame:
    """Return a one-row report stating that HMM is intentionally disabled."""
    return pd.DataFrame(
        [
            {
                "hmm_enabled": False,
                "use_as_alpha_model": False,
                "reason": reason,
                "required_next_step": "If enabled later, test state stability and run ablation net of costs.",
            }
        ]
    )
