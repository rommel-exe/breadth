#!/usr/bin/env python3
"""Round 38 gate is superseded by Round 39 rules.

Round 39 changes rarity to 5% of distinct stories and matches against each
outlet's joined text. Run the Round 39 gate with the same arguments.
"""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().with_name("round39_agreement_elements.py")), run_name="__main__")
