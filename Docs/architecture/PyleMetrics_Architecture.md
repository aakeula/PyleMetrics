# PyleMetrics - Desktop and backend architecture

Version 1.0, 27 October 2026. Companion to [PRD](../Product/PyleMetrics_PRD.md), [Source Review](../references/PyleMetrics_Source_Review.md) and [Build Prompts](../implementation/PyleMetrics_Codex_Build_Prompts.md).

## 1. Architectural decisions

Use a Python modular monolith with a native PySide6/Qt Widgets interface. Use local SQLite storage, pure calculation kernels, an application-level schedule/state machine and a clock interface. No browser, local HTTP server, cloud database or internet-dependent calculation path is needed.

The critical path is durable event/reading capture plus accurate deadline interpretation. A UI timer refresh is not the authoritative clock. Reports, slow imports and curve fitting are background jobs that cannot block recording. The application records operator-confirmed physical actions; it does not control the hydraulic system.

Recommended runtime dependencies: PySide6, NumPy, SciPy as needed, Matplotlib, SQLite through Python's sqlite3 or a single selected adapter, an XLSX writer supporting native scatter charts/cached formula outputs, an XLSX reader and ReportLab. Select exact compatible versions through an early Windows deployment/export spike and lock them. A future application may use XlsxWriter/openpyxl for its runtime XLSX needs; this document does not author or modify the supplied workbooks.

Do not introduce separate microservices or independently distributed module packages. Do not copy the GeoPy.lePRO codebase into this product without an explicit reuse review.

## 2. Combined repository structure

```text
PyleMetrics/
  pyproject.toml
  requirements.lock                    # or selected package manager's real lockfile
  README.md
  AGENTS.md                            # boundaries, stage rules, test/build commands
  THIRD_PARTY_NOTICES.md
  .gitignore
  .gitattributes
  docs/
    product/
      PyleMetrics_PRD.md
    architecture/
      PyleMetrics_Architecture.md
      decisions.md
      data_dictionary.md
      project_format.md
    references/
      PyleMetrics_Source_Review.md      # no proprietary original files by default
    implementation/
      PyleMetrics_Codex_Build_Prompts.md
      stages/                          # actual verification outcomes per commit/build
    engineering/
      methods/                         # equations, scope, units and verified references
      validation/                      # benchmark specifications and reviewer dispositions
      standards_register.md
      limitations.md
    release/
      acceptance_matrix.md
      known_issues.md
      clean_windows_checklist.md
      release_notes.md
    user/
      quick_start.md
      field_capture.md
      protocol_editor.md
      analysis_reports.md
      backup_recovery.md
  src/pylemetrics/
    __init__.py
    __main__.py                        # safe main guard, frozen-worker support
    bootstrap.py                       # dependency composition only
    domain/                            # no Qt, SQL or filesystem operations
      common/
        ids.py
        quantities.py                  # explicit units/signs/finite-value validation
        provenance.py
        statuses.py
      projects/
        models.py
      tests/
        pile.py
        test_setup.py
        equipment.py
        gauge.py
        calibration.py
      protocols/
        models.py                      # cycle/stage/schedule/profile contracts
        validation.py
      acquisition/
        readings.py                    # raw channels, acquired/entered times
        physical_events.py
        amendments.py
      assessments/
        criteria.py
        decisions.py
      reports/
        snapshots.py
        manifests.py
    engineering/                       # pure numeric calculations, Qt/database-free
      contracts.py
      units.py
      calibration.py
      settlements.py
      statistics.py                    # spread, residual, recovery, within-stage rate
      representative_points.py
      curves.py                        # datasets, not plotting widgets
      interpretations/
        diameter_fraction.py
        tangent_intersection.py        # only after validated implementation
        sustained_movement.py
      method_registry.py               # explicit versions, scope and validation status
    application/                       # workflows and interfaces
      ports/
        repositories.py
        clock.py
        notifications.py
        workers.py
        documents.py
        filesystem.py
      dto/
        requests.py
        responses.py
      projects/
        service.py                     # create/open/close/restore
      setup/
        service.py                     # pile, equipment, calibration, baseline
      protocols/
        schedule_resolver.py           # gaps/checkpoints/clock alignment -> offsets
        preview.py
        profiles.py
      runtime/
        state_machine.py               # legal recording/state transitions
        scheduler.py                   # due slots from persisted anchors
        countdown.py                   # derived display state
        recovery.py                    # restart/sleep/clock discontinuity handling
        turnaround.py                  # same-cycle boundary, independent of hold timers
      capture/
        service.py                     # validate/persist one reading/event atomically
        corrections.py
      imports/
        mapping.py
        validation.py
        commit.py
      analysis/
        service.py
        comparison.py
      assessments/
        service.py                     # configured criteria outcomes
        narratives.py                  # deterministic facts + reasons
        review.py
      reports/
        service.py                     # Generate/Preview/Save As orchestration
        contracts.py
        providers/                     # setup, import, capture, analysis and review
      revisions/
        dependencies.py
      jobs/
        coordinator.py
    infrastructure/                    # implements ports
      persistence/
        database.py
        repositories/
        migrations/
        unit_of_work.py
        locks.py
      storage/
        paths.py
        content_store.py
        staging_journal.py
      clocks/
        system_clock.py                # UTC + monotonic + session identity
      platform/
        windows_power.py               # bounded sleep-prevention request
        app_paths.py
        sounds.py
      recovery/
        drafts.py
        interrupted_jobs.py
      backups/
        snapshots.py
        archive.py
        restore.py
      imports/
        csv_reader.py
        xlsx_reader.py
        arowojobe_adapter.py
        charvet_adapter.py
      reporting/
        renderers/
          pdf.py
          xlsx.py
          figures.py
        templates/
          field_record.py
          full_report.py
        artifact_registry.py
        atomic_export.py
      workers/
        runner.py
      diagnostics/
        logs.py
        support_bundle.py
    presentation/
      desktop/
        app.py
        shell/
          main_window.py
          navigation.py
          live_banner.py
          status_bar.py
        pages/
          start.py
          overview.py
          piles_tests.py
          test_setup.py
          protocol.py
          live_test.py
          readings.py
          analysis.py
          results_review.py
          reports.py
          equipment.py
          audit_files.py
        viewmodels/
        tablemodels/
        components/
          quantity_input.py
          gauge_entry.py
          deadline_display.py
          schedule_editor.py
          quality_panel.py
          report_actions.py
        dialogs/
          import_wizard.py
          correction.py
          stage_confirmation.py
          recovery.py
          report_preview.py
          save_export.py
        plots/
          load_settlement.py
          time_series.py
        theme/
          tokens.py
          styles.qss
      figures/
        specifications.py             # consistent labels/styles across UI/PDF/XLSX
    resources/
      icons/
      profiles/
        arowojobe_project_v1.json
        charvet_project_v1.json
        user_unloading_variant_v1.json
      schemas/
      templates/
  examples/
    synthetic/                         # explicitly synthetic fixtures
    import_templates/
  tests/
    unit/
      test_schedule_resolver.py
      test_deadlines_fake_clock.py
      test_turnaround.py
      test_settlements.py
      test_calibration.py
      test_curve_selection.py
      test_criteria.py
      test_narratives.py
      test_boundaries.py
    benchmarks/
    integration/
      test_capture_persistence.py
      test_imports.py
      test_recovery.py
      test_revision_propagation.py
      test_backup_restore.py
    ui/
    reports/
      test_pdf.py
      test_xlsx.py
      test_snapshot_agreement.py
    packaging/
  tools/                               # developer-only verification utilities
  packaging/windows/
    pylemetrics.spec
    build.ps1
    installer.iss
    version_info.txt
  .github/workflows/
    windows_checks.yml                 # when CI is enabled in its dedicated repo
```

## 3. Dependency and integration rules

Domain defines facts/invariants. Engineering calculates from validated serializable inputs. Application depends on domain/engineering and ports, never on concrete Qt/storage/report renderers. Infrastructure implements ports. Presentation calls application use cases and displays DTOs. bootstrap wires concrete dependencies.

### Field capture flow

1. Operator begins input; acquisition time defaults to entry-start, with explicit correction if the observation was taken earlier.
2. View model submits raw channels, source load, event/test/stage IDs and timestamp metadata.
3. Application validates against the test's frozen configuration and current state, calls pure numeric functions, and writes reading plus calculation snapshot in one durable transaction.
4. Save confirmation follows successful commit. Failures keep entered text and a retry path; they cannot consume the scheduled slot or advance a stage.
5. Scheduler derives remaining due slots from anchored schedule and the linked saved reading. Qt signals update table, plot and countdown on the UI thread.
6. Amendments append corrected versions, invalidate dependent results and preserve historical report snapshots.

### Timer state

Use a Clock port exposing UTC now, monotonic now and session identity. FakeClock can advance simulated time without real waiting. Persist physical-event UTC anchors and resolved offsets; monotonic values are meaningful only within their session. Compare wall/monotonic progression to detect clock changes. On restart/sleep, record uncertainty and recover with explicit operator confirmation where required.

Separate runtime states: setup, ready, changing_load, holding, turnaround, inter_cycle_rest, complete, interrupted and aborted. Presentation pause is a reminder mode, not a physical loading state. Model actual transitions as append-only events, not automatic pump instructions.

### Schedule representation example

```json
{
  "profile_id": "arowojobe-project-v1",
  "standard_conformity": "not_verified",
  "cycle": 1,
  "branch": "loading",
  "target_percent_swl": 25,
  "hold_seconds": 1800,
  "input_mode": "successive_gaps",
  "input_gaps_seconds": [300, 600, 900],
  "resolved_due_offsets_seconds": [0, 300, 900, 1800],
  "anchor": "operator_confirmed_target_reached"
}
```

Do not copy client project identity into a global profile. Load-to-unload turnaround stores its own cycle-bound start/end events and maximum seconds; it is not an extra hold reading interval.

## 4. Data relationships

Project -> piles -> tests. Each test references immutable protocol, equipment/calibration, gauge/baseline and acceptance-profile versions. Test -> cycles -> stages -> physical events and scheduled reading slots. Reading links an acquisition event/stage and optionally a scheduled slot, with raw channel values and explicit normalization results.

Analyses reference reading revisions and a point-selection policy. Criterion evaluations reference analysis, criterion version and evidence. Reviews reference exact evaluated snapshots. Reports reference immutable content/evidence manifests and generated file hashes.

Suggested tables: projects, piles, tests, configurations, stages, scheduled_slots, physical_events, readings, gauge_values, amendments, analyses, selected_points, criterion_evaluations, reviews, activities, attachments, reports, jobs and schema_migrations. Apply foreign keys, uniqueness for one confirmed slot association and optimistic revisions. No global claim of approval from a local status value.

## 5. Report pipeline

Use one shared typed ReportSnapshot containing project/pile/setup, resolved protocol, raw/normalized readings, selected curve points, criteria outcomes, narrative, deviations and issue metadata. PDF and XLSX render from that snapshot, using common labels/units/figure specifications.

Native XLSX scatter charts reference the exact selected numeric table. Python calculations own engineering truth; spreadsheet formulas are transparent representations with agreement tests. Reopen exported files, compare values/chart ranges, inspect printed PDFs and test Excel recalculation where possible. Do not rely on formula strings without valid displayed values.

PDF field-sheet and complete-report layouts are separate render configurations, not duplicated domain calculations. A partial active-test report captures an explicit acquisition cutoff without locking the live workflow for long operations. Renderers have no database queries or solver calls; application resolves the snapshot first.

## 6. Storage and distribution

Managed `.pmetrics` project directory with SQLite, content-addressed originals, reports and recovery journal. Keep raw originals private and unchanged. Atomic file staging plus a recoverable journal handles filesystem/database boundaries. Backups coordinate the SQLite backup and referenced objects; restore validates checksums/paths to a new location.

Store code in a separate private PyleMetrics Git repository confirmed by the user. Do not presume the existing GeoPy.lePRO remote is correct. Ignore live project directories, real client source files, original PDF/company assets, private review evidence, logs, databases, credentials, virtual environments and built installers. Whitelist permission-cleared synthetic fixtures.

Source, templates, configuration schemas, tests, documentation and build recipes are committed per stage. Generated installer artifacts stay local or become explicitly authorized release assets later. Preserve history and unrelated changes; no force push or automatic visibility change.

## 7. Delivery design checkpoints

- Stage 1 must prove Qt, numerics, XLSX native charts/cached values and PDF can be bundled.
- Storage precedes live timing so saved events/deadlines survive crashes.
- Protocol preview precedes field capture so interval semantics are testable.
- Basic reporting begins with persisted setup/import/capture activities.
- Import adapters preserve known source errors; they never become silent cleaners.
- Analysis/criteria remain independent of live entry and optional when evidence is missing.
- Final release qualification tests source, packaged runtime and actual clean-machine behaviour separately.
