"""Packing hydraulics and mass transfer, behind one interface.

The rate-based column asks a packing for five things and nothing else:
effective interfacial area, the two film coefficients, a heat-transfer
coefficient, and pressure drop. Everything packing-specific lives here, so a
correlation can be swapped without touching the solver -- which is the whole
point of the review's insistence on interchangeable correlations.

Two implementations ship:

``LumpedPacking``
    Coefficients supplied directly. No correlation, no invented data, and it is
    what lets the rate-based model be compared against the release 0.1
    transfer-unit model on equal terms.

``OndaPacking``
    The Onda, Takeuchi & Okumoto (1968) correlations. Random packing only.
"""

from .base import Packing, PackingTransfer  # noqa: F401
from .lumped import LumpedPacking           # noqa: F401
from .onda import OndaPacking               # noqa: F401
