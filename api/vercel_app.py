"""Load the FastAPI package when the service root is this directory."""

from importlib import import_module
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
app = import_module(f"{root.name}.main").app
