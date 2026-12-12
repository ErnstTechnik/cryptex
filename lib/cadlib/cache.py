# Copyright (C) 2026 ErnstTechnik and the Cryptex contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Is a stored result still the one the current inputs would give? Used for the engraved symbol ring of the cryptex, which takes a minute to build.

A result is stored with the parameters its construction read (params.record_reads) and their values, and a digest of the files that build it. It is fresh only if every
one of those parameters has the same value now and the digest is the same: a parameter the construction never read cannot make it stale, and any change of a file that
builds it does.
"""
import hashlib
import os


def digest(root, patterns):
    """SHA-256 over the names and the bytes of the files that match `patterns` (paths relative to `root`; a path ending with '/' means every file in that folder), sorted."""
    names = []
    for pat in patterns:
        full = os.path.join(root, pat)
        if pat.endswith("/"):
            names += [os.path.join(pat, f) for f in sorted(os.listdir(full)) if os.path.isfile(os.path.join(full, f)) and not f.endswith((".pyc", ".bak"))]
        else:
            names.append(pat)
    h = hashlib.sha256()
    for name in sorted(names):
        h.update(name.encode())
        with open(os.path.join(root, name), "rb") as handle:
            h.update(handle.read())
    return h.hexdigest()


def value_of(p, dotted):
    """The value of 'section.key' in the parameters `p`."""
    for name in dotted.split("."):
        p = getattr(p, name)
    return p


def make_meta(reads, p, sources):
    """What to store beside the result: the parameters read, with their values now, and the digest of the sources."""
    return {"reads": {key: repr(value_of(p, key)) for key in reads}, "sources": sources}


def is_fresh(meta, p, sources):
    """(True, '') if the stored result is still the one the parameters `p` and the files give, else (False, why)."""
    if meta.get("sources") != sources:
        return False, "the files that build it changed"
    for key, stored in meta.get("reads", {}).items():
        try:
            now = repr(value_of(p, key))
        except Exception:
            return False, "parameter %s is gone" % key
        if now != stored:
            return False, "parameter %s changed" % key
    return True, ""
