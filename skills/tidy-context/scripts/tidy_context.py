"""Entry point of the skill: runs the tidy-context core CLI from the copy next to this file.

    python3 scripts/tidy_context.py status      (Windows: python scripts/tidy_context.py status)

No install step, no network, standard library only. The folder tidy_context_core/ beside this script is a
verified copy of the core (see CORE_SHA256).
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from tidy_context_core.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
