import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent/'review20'))
import motion
from arms import export
export()
