# Stage 6 analysis workflow

Open a managed project, then select **Analysis**. Nothing is inferred from the synthetic demonstration shown before a project is open. Analysis never changes physical load, starts clocks, changes gauge baselines, or evaluates acceptance/failure.

## Select and save observations

1. Select a persisted execution or historical import. Enter an analysis name and reviewer.
2. For historical imports, review the table assigning every source row to a distinct contiguous stage group, cycle, branch and target in kN. The initial one-row groups are unconfirmed placeholders. Use `initial`, `baseline`, `loading`, `reloading`, `peak`, `unloading` or `zero_recovery`. Completeness is explicitly `yes` or `no`. Enter the grouping review reason. These are analytical annotations, never fabricated physical events.
3. Preview selection. By default the representative of each stage is its latest eligible acquisition with a valid mean and actual load. The full path follows acquisition UTC chronology, or explicitly labelled source order if dates are incomplete. Equal times retain source entry order. Repeated loads are distinct; no averaging, load sorting, baseline reset or smoothing occurs. Missing representatives break the full path.
4. Actual load is the default X value. Pressure-derived load retains its frozen calibration provenance. The optional target fallback is explicit and appears in axis labels, point details and tables as `TARGET FALLBACK (not measured)`. It never replaces a supplied actual load.
5. Incomplete stages remain provisional by default. For live sources, completeness requires physical closure and a valid effective mean for every resolved reading slot. Missed/unrecorded slots remain visible. Historical completeness is a reviewed annotation. You may exclude provisional endpoints with the checkbox.
6. Use the reading and stage selectors with a reason to exclude observations or review a representative override. Excluded/superseded source records remain in source details and the frozen snapshot. Clear overrides to restore the default selection. A save requires the reviewer; corrections require a revision reason and append a new immutable analysis/activity.

## Direct loading is an explicit composite

Select the direct loading checkbox to create a separate loading-only composite. It selects the **latest loading/reloading/peak stage endpoint at each increasing target level**. Only the initial zero can supply its zero point; a final recovery zero cannot replace it. The labelled synthetic reference selects the later cycle-2 200 kN endpoint, 0.616 mm, instead of the earlier 0.598 mm endpoint. This is a selection regression, not an independent validation of client data or a claim of uninterrupted virgin loading.

The X coordinates still use the selected observations' actual loads. Actual loads can differ from their targets and can be non-monotonic; the measured values are retained and warned about. A reviewed direct override must reference an eligible selected loading endpoint at that target level. Override the stage representative first if an earlier observation within that stage is required. Every policy and override reason, cycle, stage and reading ID is retained.

## Charts and source navigation

The chart selector offers the full curve, optional direct composite, raw observation mean overlay, individual gauge movement series, stage settlement versus acquisition time, load versus acquisition time and timing adherence. Full/direct load axes are horizontal at the top; movement increases downwards. Gauge movement uses the original frozen baselines, not fresh cycle zeros. Missing channels break gauge paths.

Hover a point for its reading ID, values, load provenance and series. Click it to select/open the exact source row; the source details include raw channels, original formulas/caches/cells for imports, timestamps and warnings. The selected-point and source-row tables also support keyboard selection. Endpoint, maximum observed mean and latest observation are separate values/IDs; the latest observation can have an unavailable mean.

Time plots use acquisition UTC differences, labelled estimates. Live stage time uses the recorded physical target anchor. A historical stage uses its first acquired observation as an explicitly labelled observational origin. Missing/uncertain dates disable elapsed-time views rather than invent dates or midnight rollover. Gauges can instead use an explicitly labelled source ordinal. Timing adherence plots signed acquisition-minus-due seconds; marked-missed and unresolved slots remain in the timing evidence table and are never plotted as zero deviation. Clock/sleep/restart warnings remain visible.

## Immutable exports

Save the analysis, then request its draft PDF in **Snapshot exports**. Rendering uses the existing background report provider. **Reports** provides Preview, Issue, native Save As and the immutable central register. Wait for the reported completion/failure, then refresh the analysis report selector.

Select that registered report before exporting a companion SVG, selected-point CSV, or XLSX. These use its saved analysis snapshot even if the displayed preview or project has since changed. SVG exports the selected view; a view absent from that registered snapshot fails explicitly. PDF includes all its configured views, selected-point tables and timing evidence. The XLSX includes native straight-segment XY scatter charts, selected points, per-series point IDs, exact-value text and preserved source-row details. Chart titles, units, directions, policies and IDs come from the same dataset as the UI/PDF/SVG.

XLSX values are deliberately frozen, with no formulas or workbook recalculation dependency. Excel chart numeric precision is limited to roughly 15 significant digits; exact decimal strings accompany plotted numeric cells. Imported source formulas remain inert lineage, never executable chart inputs. Excel edits do not update the application. Excel's 255-series chart limit causes an explicit export failure; use PDF/SVG for that dataset. This stage provides analytical figures/tables, not the complete Stage 8 field-sheet/report template.

Source/setup amendments mark saved analysis **STALE** on entering/refreshing the Analysis route. This is conservative: any revision to a setup record captured in its dependency cutoff requires review, even if a particular chart does not use that field. Saved data and issued artifacts never recompute in place. Review the current source, preview and save a new revision. An old report retains freshness as assessed at generation; current freshness is shown in the workspace and on newly generated reports.

See [Stage 6 verification and qualification limits](../implementation/stages/prompt-6.md), [project format](../architecture/project_format.md), and [historical import workflow](stage5_imports.md).
