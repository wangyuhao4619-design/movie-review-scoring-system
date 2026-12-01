from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
if (ROOT/'.deps').exists():
 if sys.version_info[:2]!=(3,12) or sys.maxsize<=2**32:
  raise RuntimeError('Bundled dependencies require 64-bit Python 3.12. Start this project with run.ps1 or the project launcher; Python 3.14 is incompatible.')
 sys.path.insert(0,str(ROOT/'.deps'))
if (ROOT/'.ml_deps').exists():sys.path.append(str(ROOT/'.ml_deps'))
