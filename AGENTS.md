# Repository instructions

Build only the requested prompt in Docs/implementation/PyleMetrics_Codex_Build_Prompts.md and apply its standing instruction. Read all four planning documents first. Product: PyleMetrics; package: pylemetrics.

Keep domain and engineering pure. Application may depend on those layers, never Qt or concrete infrastructure. Presentation displays DTOs and calls application use cases; no SQL, engineering formulas or authoritative timers in widgets. Bootstrap composes dependencies. Frozen entry points use a main guard and freeze_support.

Use synthetic fixtures only. Do not copy or modify GeoPy.lePRO. Do not add client originals, real projects, credentials, logs or builds to Git. Preserve source precision and lineage; never invent standards approval or acceptance criteria.

Windows commands: `.venv/Scripts/python.exe -m pytest`; `.venv/Scripts/python.exe -m pylemetrics --smoke output/ui`; `./packaging/windows/build.ps1`. Install with `pip install --require-hashes -r requirements.lock`, then `pip install --no-deps --no-build-isolation -e .`.

Record performed and unperformed checks per stage. Review the diff, commit task files and push only to confirmed private PyleMetrics remote. Never force push or publish a release by assumption.
