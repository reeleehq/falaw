"""One licence vocabulary for every falaw ledger (falaw#110).

Licences are named by an SPDX identifier where one exists and by a
``LicenseRef-*`` identifier (SPDX's own convention for bespoke terms) where it
does not. The terms ledger (:mod:`falaw.terms`) and the ComfyUI licence screen
(:mod:`falaw.comfyui.licences`) validate against this one definition, so the
same licence is never spelled two ways.

The vocabulary itself lives in looks (``looks/data/licence_vocabulary.json``,
validated at import, looks#58): this module re-exports its names so the two
packages cannot disagree. To admit another SPDX id, add it there.

>>> is_valid_licence("Apache-2.0")
True
>>> is_valid_licence("MIT OR Apache-2.0")
True
>>> is_valid_licence("flux-1-dev-non-commercial-license")
False
"""

from __future__ import annotations

from looks.licence import (
    LICENSE_REF,
    SPDX_IDS,
    UNKNOWN_LICENCE as UNKNOWN,
    is_valid_licence,
    validate_licence,
)

__all__ = [
    "LICENSE_REF",
    "SPDX_IDS",
    "UNKNOWN",
    "is_valid_licence",
    "validate_licence",
]
