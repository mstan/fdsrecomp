"""Reuse the toolchain helper pinned by this FDS engine."""
from pathlib import Path
import os
import runpy
root = Path(os.environ.get('NESRECOMP_ROOT', Path(__file__).resolve().parents[2] / 'external/nesrecomp'))
globals().update({k:v for k,v in runpy.run_path(str(root / 'tools/cyc/nested_build.py')).items() if not k.startswith('__')})
