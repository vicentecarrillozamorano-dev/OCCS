"""Physical property layer.

Deliberately independent of every capture model: nothing here imports from
occs.capture. That separation is what allowed release 0.1's provisional VLE to
be replaced by release 0.2's speciation model without touching a solver -- the
absorber changed by one argument.

Use :mod:`occs.properties.vle` rather than importing a VLE model directly, so
that the choice of model stays explicit and switchable.
"""

from . import gas, mea_speciation, mea_vle_screening, vle  # noqa: F401
