# Profile Advertising Data supplement

This directory holds profile-defined Advertising Data payload layouts. Core
Specification Supplement schemas stay in `tools/gss_ir/ad_supplement/`. Assigned
`value` and `name` identity still comes from
`bluetooth_sig/assigned_numbers/core/ad_types.yaml`.

Document identity, wire-layout forms, and standalone-document rules match the
Core supplement README. Keep one YAML file per AD type identifier.

Do not add a profile type when the retained text does not define a complete
layout that schema version 1 can express. Mesh profiles stay out of this
directory.
