"""Game folders used by the build scripts. Set UQM_DIR and MEGAMOD_DIR to your
own installations (the folders that contain the content/ directory)."""

import os
from pathlib import Path

UQM = Path(os.environ.get("UQM_DIR", r"C:\Games\UQM"))
MEGAMOD = Path(os.environ.get("MEGAMOD_DIR", r"C:\Games\UQM-MegaMod"))
