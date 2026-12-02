# Sphinx configuration for the StarV / ICFEM 2025 artifact documentation.
#
# Build locally:   sphinx-build -b html docs docs/_build/html
# Hosted build:    see ../.readthedocs.yaml

import os
import sys

sys.path.insert(0, os.path.abspath('..'))

project = 'StarV — Quantitative Verification of Massive Linear Systems'
author = 'Qing Liu, Yuntao Li, Sung Woo Choi, Luan Viet Nguyen, Hoang-Dung Tran'
copyright = '2025-2026, V2A2 (BSD 3-Clause License)'
release = ''
version = ''

extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.autosummary',
    'sphinx.ext.napoleon',
    'sphinx.ext.viewcode',
    'sphinx.ext.mathjax',
    'myst_parser',
]

source_suffix = {'.rst': 'restructuredtext', '.md': 'markdown'}
myst_enable_extensions = ['dollarmath', 'colon_fence']

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# --- autodoc -----------------------------------------------------------------
# Heavy or licensed dependencies are mocked so that the API reference can be
# built (e.g. on Read the Docs) without Gurobi, PyTorch, ONNX or TensorFlow.
autodoc_mock_imports = [
    'gurobipy', 'torch', 'torchvision', 'onnx', 'onnx2pytorch', 'onnxruntime',
    'tensorflow', 'plotly', 'polytope', 'pypoman', 'glpk', 'cdd', 'sklearn',
    'ipyparallel', 'cv2', 'PIL', 'h5py', 'pandas', 'termcolor',
]
autodoc_default_options = {
    'members': True,
    'undoc-members': True,
    'show-inheritance': True,
    'member-order': 'bysource',
}
autodoc_member_order = 'bysource'
autosummary_generate = True
napoleon_google_docstring = True
napoleon_numpy_docstring = True

# --- HTML --------------------------------------------------------------------
html_theme = 'sphinx_rtd_theme'
html_static_path = ['_static']
html_logo = '../v2a2_logo.png'
html_theme_options = {'navigation_depth': 4, 'collapse_navigation': False}
