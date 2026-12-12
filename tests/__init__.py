"""Test package defaults for explicit provider simulations only."""

import os

# Legacy provider fixtures opt in explicitly; production code defaults to disabled.
os.environ.setdefault("NOMINATIM_AUTO_ENABLED", "1")
