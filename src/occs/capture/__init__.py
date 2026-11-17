"""Capture technologies, all behind the single CaptureUnit interface.

The interface -- not the transport physics -- is where this project's value
concentrates, because the two technologies in scope share no transport
equations: a solvent absorber is a reactive two-phase contactor, a
gas-separation membrane is single-phase permeation driven by a partial
pressure ratio. What they share is the ship: the same exhaust upstream, the
same utilities, the same CO2 conditioning and storage, the same reporting.
"""

from .base import CaptureResult, CaptureUnit  # noqa: F401
from .absorber_ntu import ScreeningAbsorber    # noqa: F401
from .absorber_rate import (                   # noqa: F401
    LiquidProperties, RateAbsorberSpec, RateBasedAbsorber,
)
from .membrane_ws import ScreeningMembrane     # noqa: F401
from .membrane_cascade import (                # noqa: F401
    CascadeSpec, PermeanceSet, ScreeningMembraneCascade,
)
