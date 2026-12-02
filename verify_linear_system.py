#!/usr/bin/env python3
"""Verify a user-defined linear system against ProbStarTL specifications.

Usage:
    python verify_linear_system.py examples/linear_systems/harmonic_oscillator.json
    python verify_linear_system.py my_system.json -o results.json --plot reach.png

See StarV/verifier/krylov_func/linear_system_verifier.py and the documentation
page "Verifying your own system" for the configuration format.
"""
import os
import sys

# run against this checkout even when StarV is not pip-installed
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from StarV.verifier.krylov_func.linear_system_verifier import main

if __name__ == '__main__':
    sys.exit(main())
