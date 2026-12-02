StarV — Quantitative Verification for Temporal Properties of Massive Linear Systems
===================================================================================

This is the documentation of the software artifact accompanying the ICFEM 2025 paper
*Quantitative Verification for Temporal Properties of Massive Linear Systems*
(Q. Liu, Y. Li, S. W. Choi, L. V. Nguyen, H.-D. Tran; LNCS 16229, pp. 305–328,
`doi:10.1007/978-981-95-4213-0_17 <https://doi.org/10.1007/978-981-95-4213-0_17>`_).

The artifact is a snapshot of the `StarV <https://github.com/V2A2/StarV>`_ verification
tool. It computes *probabilistic reachable sets* (ProbStar signals) of discrete-time linear
systems with thousands of state variables using Krylov-subspace methods, and verifies
*temporal* specifications written in ProbStar Temporal Logic (ProbStarTL), returning the
probability of satisfaction instead of a plain yes/no answer.

.. toctree::
   :maxdepth: 2
   :caption: User guide

   overview
   installation
   quickstart
   verify_own_system
   architecture
   reproduce_icfem2025

.. toctree::
   :maxdepth: 2
   :caption: API reference

   api/modules

Indices
-------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
