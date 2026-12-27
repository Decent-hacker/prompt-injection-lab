"""Start the training demo on this computer only: python -m training"""

import sys
from pathlib import Path

from lab.launch import run_streamlit

if __name__ == "__main__":
    print("TRAINING ONLY: this build is weak on purpose. It uses fake data and stays local.")
    sys.exit(run_streamlit(Path(__file__).parent / "app.py", port=8602))
