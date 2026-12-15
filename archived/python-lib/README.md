# Archived Python runtime

This directory is a frozen snapshot of the former `bluetooth-sig` Python product.
The maintained project is the C11 `btsig` library and its build-time Python generator
under `tools/`.

The snapshot was assembled from `v2_dev` commit `92ba1735` and is retained for
historical reference. It is not imported, installed, built, tested, linted, or
published by the active repository workflows. Do not use this directory as a
source for new C11 behaviour or as a maintained Python implementation.

The original source layout is preserved under `src/bluetooth_sig/`. Its historical
tests, examples, scripts, packaging metadata, type stubs, build hook, and workflow
snapshots are stored alongside it. See [MANIFEST.md](MANIFEST.md) for the retained
layout.
