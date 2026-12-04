# Importing any helper installs the suite-wide isolation guard: no test may touch the real
# home, Claude dir or scheduler. `discover -s tests` imports this package before any test
# module; tests/__init__.py imports it for `unittest tests.<module>`.
from . import isolation  # noqa: F401
