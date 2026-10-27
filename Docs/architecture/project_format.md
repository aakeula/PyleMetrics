# Managed project format - Stage 2

Version 0.2.0, schema 2. A `.pmetrics` project is a local directory, not a single file. Choose an unsynced local disk. UNC paths and configured OneDrive roots are refused; other sync clients cannot be reliably detected and must be avoided by the operator.

- `manifest.json`: format identity, project UUID, schema/app versions and creation time.
- `project.sqlite`: SQLite with foreign keys, WAL and FULL synchronous mode. Use the application backup command while open; do not copy only the main DB file or omit WAL.
- `objects/sha256/<digest>`: original attachment bytes, deduplicated by SHA256; original filename/author retained in SQLite. Files are never executed.
- `reports/<report UUID>/setup.pdf`: immutable report bytes, matching persisted snapshot and hash.
- `staging/<operation UUID>`: fsynced file candidates; `operations` rows journal publication and DB registration. Open recovers journaled operations before allowing new work. Missing/corrupt staged data gives an explicit recovery error. Orphan candidates without a committed journal row are non-authoritative and excluded from backups.
- `backups/pre-migration-<UUID>.zip`: consistent backup before each schema upgrade.
- `writer.lock`: nonblocking OS byte lock on Windows; process exit releases ownership. A leftover filename does not mean a project is locked. Never delete a lock to bypass an active writer.

Setup uses one append-only `revisions` table, with `(id, version)`, record kind and validated JSON data. Identifiers are case-insensitively unique within their setup kind. Current records are highest revisions; earlier versions remain. `activities` freezes the complete setup and evidence cutoff with UUID/sequence, author, reason, acquired/entered timestamps and IANA timezone. Corrections require expected version and reason. Triggers reject update/delete of revisions, activities, attachments and reports. This is application integrity, not encryption or tamper-proof external authentication.

Setup kinds: project, pile, test, equipment, calibration and gauges. Relationships are validated by the application. SWL and planned maximum are separate setup values. Actual applied load and interpreted failure load remain null/unavailable. Four gauges are offered by default; 1-16 unique channels are supported with explicit resolution and optional baseline. Missing baseline is not zero. Pressure/load calibration direction, input/output units, coefficient, offset and input range are explicit, with no global coefficient and no engineering conversion executed in this stage.

Schema 1 creates the revision/activity/evidence/report/journal tables and immutable triggers. Migration 1 -> 2 adds the activity-time index and migration record. Opening checks schema versions before migration, takes a SQLite backup plus referenced objects/reports, and refuses newer schemas. Migrations do not remove saved setup evidence.

Manual ZIP backups include a SQLite backup API snapshot, manifest, every referenced object/report, and `backup.json` with SHA256 checksums. Written ZIP CRC is checked. Restore validates names, duplicate/case-colliding entries, hashes, DB integrity, referenced files and unresolved operations in a staged sibling directory, then publishes only to a new nonexistent `.pmetrics` destination. Existing projects/backups are not overwritten. No symlinks or traversal paths are accepted. Attachments: 256 MiB each; restore: 10,000 entries / 2 GiB expanded total / 1 MiB descriptor. These are protective limits, not qualified workload claims.

A frozen `SetupReportSnapshot` contract serializes the exact selected activity, status, report identity/revision, generated time and scope warning. PDF renderers never query the DB. Regeneration or issue creates a new report row/artifact; old issued bytes and snapshots are retained. Issued is a local document state, not engineering approval or a digital signature. Save As makes an atomic external copy and does not modify the registered artifact.

Setup, evidence, backup and report work is serialized in this stage. Background job/performance qualification must precede concurrent live capture. No physical test events, observations, schedules or clocks are implemented yet.
