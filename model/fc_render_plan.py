# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""fc_render_plan.py -- run INSIDE FreeCAD: plan sections of the plate, a symbol ring and a code ring (with its decoys and groove) of the cryptex, to look at the
lines between the symbols and the decoys. Environment: CX_REPO, CX_OUT, CX_SET. Writes plan_sections.png in CX_OUT."""
import json
import os
import sys
REPO, OUT = os.environ["CX_REPO"], os.environ["CX_OUT"]
sys.path[:0] = [os.path.join(REPO, "lib"), os.path.join(REPO, "model")]
try:
    from FreeCAD import Vector
    from cadlib import params
    import plan
    from parts import cryptex
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p = params.load(params.default_path(REPO), json.loads(os.environ.get("CX_SET", "{}")))
    items = [("plate rim (z = 2)", cryptex.build_guide(p), 2.0), ("symbol ring (z = 5)", cryptex.build_symbol_ring(p), 5.0),
             ("code ring 1, decoys (z = 1)", cryptex.build_code_ring(p, 0), 1.0), ("code ring 1, groove (z = 4.25)", cryptex.build_code_ring(p, 0), 4.25)]
    fig, axes = plt.subplots(1, 4, figsize=(22, 6))
    for ax, (title, shape, z) in zip(axes, items):
        for wire in shape.slice(Vector(0, 0, 1), z):
            pts = wire.discretize(Deflection=0.03)
            ax.plot([q.x for q in pts], [q.y for q in pts], lw=0.8, color="#1f3b73")
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=9)
    fig.savefig(os.path.join(OUT, "plan_sections.png"), dpi=90)
except Exception:
    import traceback
    open(os.path.join(OUT, "plan_sections.err"), "w").write(traceback.format_exc())
sys.stdout.flush()
os._exit(0)
