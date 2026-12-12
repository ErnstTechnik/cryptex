# Build
## REQ-Cryptex-F-Build-0001 — One parameter file
`model/parameters.toml`, every value tagged by provenance. **Status:** Confirmed.
## REQ-Cryptex-F-Build-0002 — Checks that can fail
Every check is under `tools/mutate.py`. **Status:** Confirmed.
## REQ-Cryptex-F-Build-0003 — Pure-Python plans, tested without FreeCAD
`model/plan.py` holds the decisions (angles, pitches, code, overhang); unit tests run in under a second. **Status:** Confirmed.
## REQ-Cryptex-F-Build-0004 — FreeCAD version pinned and watched
`model/freecad-version.toml` and `tools/canary.py`. **Status:** Confirmed.
## REQ-Cryptex-F-Build-0005 — Versioned engraving
Version and maker text come from `VERSION` and parameters, never from a string in code. **Status:** Confirmed.
