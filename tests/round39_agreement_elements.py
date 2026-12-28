#!/usr/bin/env python3
"""Round 39 gate is superseded by Round 40 rules.

Round 40 adds name validation, joined-copy handling, expanded numbers/dates
and blocked-card floors while keeping the Round 39 display and proof checks.
Run the Round 40 gate with the same arguments.
"""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().with_name("round40_agreement_elements.py")), run_name="__main__")
