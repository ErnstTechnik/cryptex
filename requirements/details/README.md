# Register of details

A **detail** is a local feature that no function asks for by itself (grip, edge radius, engraved text, mark). Each one is driven by parameters of `[details.<part>]` in `model/parameters.toml`; `tools/check_details.py` fails if a parameter has no entry, or the reverse.

## Entry format (read by the checker)
```
## DET-<Part>-nnnn — Title
<a id="DET-<Part>-nnnn"></a>
- **Parameters:** `details.<part>.<name>`, …
- **Kind:** functional | safety | manufacturing | assembly | ergonomic | economic | aesthetic
- **Realises:** REQ-Cryptex-F-…  (functional)
- **Why:** …
- **Requested by:** who, when.
- **Status:** Confirmed | Proposed | Provisional | Rejected
- **Verified by:** a check, or visual.
```
A rejected detail is not deleted. A change to a detail goes with its parameter and its entry in one commit.
Files: [DET-Wheel](DET-Wheel.md) · [DET-Text](DET-Text.md) · [DET-Core](DET-Core.md)
