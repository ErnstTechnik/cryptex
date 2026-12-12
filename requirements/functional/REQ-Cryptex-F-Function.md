# Function
## REQ-Cryptex-F-Function-0001 — Opens only on the code
The box opens if and only if every ring shows the code; any other combination keeps it closed. **Status:** Proposed. **Verified by:** check "code opens, others do not" (plan level: `plan.opens`); the feel on a printed part is not verified.
## REQ-Cryptex-F-Function-0002 — Rings turn freely and stay in place
Each ring turns by hand without catching and holds its position when released (index detent), at the `rotation_clearance` measured on a test piece. **Status:** Proposed. **Verified by:** turning the rings of a print (works, clearance not measured); no detent is modelled.
## REQ-Cryptex-F-Function-0003 — The code can be changed
The part that carries the symbols (symbol ring) is separate from the part that carries the code (code ring): changing the code means re-indexing the code ring in the symbol ring, with no new part. **Status:** Confirmed (maintainer, 2026-12-05). **Verified by:** plan: every offset of the code ring gives a distinct code (`plan.serration_offsets`).
## REQ-Cryptex-F-Function-0004 — Decoy notches
Decoy notches, short along the axis, blur the feel of the rails when each ring is turned under tension. **Status:** Confirmed as a wish (maintainer, 2026-12-05); cut in the code rings; their feel is not reported.
## REQ-Cryptex-F-Function-0005 — A cavity holds a small object
The box has a cavity of at least `cavity_min_diameter`; nothing else is stored in it by design. **Status:** Confirmed (a small object; size to give). **Verified by:** check "cavity".
## REQ-Cryptex-F-Function-0006 — Indexing of the rings
`mechanism.indexing` is `none`, `detent` or `ratchet` (one way only); the choice is made from a test because a detent wears. **Status:** Confirmed as a parameter to test (maintainer, 2026-12-05). **Verified by:** not tested.
## REQ-Cryptex-F-Function-0007 — The stack is held by a bayonet collar
The rings are held on the guide tube by a collar with three bayonet lugs (L-shaped grooves cut into the tube wall so the rings slide over it, a fixed locked angle, a relief for the rail on the slot when locked); turning it back lets the code be changed. The closed container prevents the collar from being turned. **Status:** Confirmed to try (maintainer, 2026-12-05). **Verified by:** the printed cryptex (works).
## REQ-Cryptex-F-Function-0008 — The code ring is keyed with one step per symbol
The code ring and the symbol ring mate in as many positions as there are symbols, by a polygon of one side per symbol (or, when the polygon cannot lock, 45-degree teeth), so that every symbol is reachable and the codes stay aligned. **Status:** Confirmed (maintainer, 2026-12-05). **Verified by:** plan tests (`polygon_sides`, `interface_mode`), check "The code ring is keyed in the symbol ring", the printed cryptex.
