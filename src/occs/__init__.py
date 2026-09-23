"""occs -- open-source simulation of on-board carbon capture and storage.

Release 0.6: ship-side integration -- pumps, measured exhaust, recorded time
series, Simulink load maps, techno-economic and LCA screening layers, an
integrated N_OG for curved lines and a public design-column API. See
CHANGELOG.md. The 0.5 notes follow.

Release 0.5: load-profile evaluation, and a hardening pass on 0.4.

The question this release answers is the one the ANILLO-CC target vessels pose:
small craft with engines below about 750 kW spend much of their time at low
load, so a capture plant must be judged over the vessel's operating PROFILE,
not at one design point. ``occs.profile`` sizes the column at a design load
and then operates the fixed geometry across the profile by varying only the
solvent flow, bypassing exhaust above the design load and respecting the
liquid distributor's turndown below it (the method of Oh et al., 2024). The
exhaust at each load comes from an engine map -- combustion inputs or a
measured analysis -- and the carbon-free waste heat the exhaust can give is
evaluated at every load.

Release 0.5 also fixes what an independent review of 0.4 found; the most
consequential were that the waste heat the case declared was never credited,
that an absorber without a stripper section got regeneration heat for free,
that bare numbers in a case file were read silently as SI, that the gas heat
capacities had lost their cubic term, and that the rate-based column used
water's Henry constant while documenting the solution's. See CHANGELOG.md.

Building blocks, unchanged in structure:
  * speciation thermodynamics (0.2) with the heat of absorption PREDICTED,
    recalibrated in 0.4 over 40-120 degC against the IDAES MEA package;
  * a rate-based packed absorber (0.3), now solved by a coloured-Jacobian
    Newton method about fifty times faster than before;
  * a short-cut regeneration loop that predicts the lean loading and the
    reboiler duty;
  * a multicomponent membrane cascade.

Every equation is numbered and cross-referenced to docs/theory.md, which also
records the source of every correlation and parameter. No equation exists
only in code.

What this release is NOT:
  * validated against MEASURED data -- the VLE target is itself a model
    (validation/datasets.md), and the IDAES cross-check shares its lineage;
  * dynamic -- the load profile is a sequence of steady states, and the
    solvent inventory's time constant is not modelled.
"""

from .case import Case                       # noqa: F401
from .chain import ChainResult, run          # noqa: F401
from .capture import CaptureResult, CaptureUnit  # noqa: F401
from .capture import ScreeningAbsorber, ScreeningMembrane  # noqa: F401
from .capture import (  # noqa: F401
    LiquidProperties, RateAbsorberSpec, RateBasedAbsorber,
)
from .packing import LumpedPacking, OndaPacking, Packing  # noqa: F401
from .transport import (  # noqa: F401
    ConstantEnhancement, DeCourseyEnhancement, PseudoFirstOrderEnhancement,
)
from .capture import (  # noqa: F401
    CascadeSpec, PermeanceSet, ScreeningMembraneCascade,
)
from .loop import LoopResult, StripperSpec, solve_loop  # noqa: F401
from .properties import vle  # noqa: F401
from .reporting import compare, report       # noqa: F401
from . import profile                        # noqa: F401
from . import (  # noqa: F401  [0.6]
    auxiliaries, diagnostics, economics, export, lca, timeseries,
)

__version__ = "0.6.0"
__all__ = [
    "Case", "run", "ChainResult", "CaptureUnit", "CaptureResult",
    "ScreeningAbsorber", "ScreeningMembrane", "report", "compare",
    "StripperSpec", "LoopResult", "solve_loop", "vle",
    "ScreeningMembraneCascade", "CascadeSpec", "PermeanceSet",
    "RateBasedAbsorber", "RateAbsorberSpec", "LiquidProperties",
    "Packing", "LumpedPacking", "OndaPacking",
    "ConstantEnhancement", "DeCourseyEnhancement",
    "PseudoFirstOrderEnhancement", "profile",
    "auxiliaries", "diagnostics", "economics", "export", "lca", "timeseries",
    "__version__",
]
