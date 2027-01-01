# SnowPiercer — Integration & Operations (SP-OPS)

Foundation release **v0.1.0**, 15 November 2026. Extracted from `TrainOS_Workspace(5).zip`; no other module release was silently upgraded. This package implements an offline **NO-GO** inventory and dependency/evidence observer, not an independent permit authority, integration E2E environment or operational controller.

From the SnowPiercer workspace root:

```sh
python3 tools/run_ops_assessment.py
python3 -W error::ResourceWarning -W error::DeprecationWarning -m unittest discover -s subsystems/operations/tests -v
```

Default assessment: `verification/ops-assessment.json`. Exit 0 means all referenced local files are present and no digest mismatch was found; **it does not indicate GO**. Exit 2 means missing/mismatched/unsafe local evidence. Any assessment remains `decision: NO_GO` and `operationalReady: false`.

Canonical snapshot: `config/catalog.json`; interface proposals: `contracts/interfaces.json`; design and gates: `docs/`. The existing six independent integration probes remain in `integration/` unchanged. There is no external protected root, MAC validation, physical HIL, signed approval or certified production deployment.

## SP-OPS v0.2.0 · SP-00001

From the repository root, run `python -m subsystems.operations.branch_catalog`
to validate and print the nine branch pins captured before the first roadmap
changes on 2027-01-01. The command works offline. Pins describe that date,
not the current heads. The archived ECO-001 catalog remains unchanged.

## SP-OPS v0.3.0 · SP-00002

Run `python -m subsystems.operations.compare_branches` at the repository root.
The [five differences](evidence/branch-comparison-2027-01-01.json) compare
version labels by module ID. A match does not establish source identity, a
passing regression or readiness. A newer archived Energy label does not
make that version available in Git.
