#!/usr/bin/env python3
"""Round 39 gate is superseded by Round 43 rules.

Run the Round 43 chip self-sufficiency gate with the same arguments.
"""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().with_name("round43_agreement_elements.py")), run_name="__main__")
