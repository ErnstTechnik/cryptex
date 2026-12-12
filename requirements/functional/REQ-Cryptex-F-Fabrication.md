# Fabrication
## REQ-Cryptex-F-Fabrication-0001 — No support, 45 degrees at most
Every printed face that looks downwards is at most `max_overhang_angle` (45 degrees) from the vertical, except the face on the bed; `bridge_max = 0`: no horizontal ceiling. **Status:** Confirmed (maintainer, 2026-12-05). **Verified by:** check "overhang" on the STL in print orientation (`plan.overhang_violations`), under mutation.
## REQ-Cryptex-F-Fabrication-0002 — Engraving is a 45-degree V groove
Symbols and texts are cut as V grooves with 45-degree flanks (no vertical-wall pocket, so no bridge). **Status:** Confirmed (maintainer, 2026-12-05). **Verified by:** check "engraved stroke at least a nozzle wide" (V trace: opening = 2 x depth) and, for filled digits, check "Engraved symbols keep their stem and depth" (depth at most half the mean stroke of the thinnest digit, F-009) and the overhang check of the engraving (the 45-degree flank is a staircase of 0.1 mm steps, F-011).
## REQ-Cryptex-F-Fabrication-0003 — Clearances are measured, then fixed
One tolerance per kind of clearance, values from test pieces, whole layers where a gap is decided by a layer. **Status:** Confirmed.
## REQ-Cryptex-F-Fabrication-0004 — Print orientation of each part
Rings, core and cap are printed with their axis vertical. **Status:** Proposed (reasoned: a groove along the axis has no overhang).
