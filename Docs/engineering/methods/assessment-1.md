# Assessment method 1: configured comparisons and measured crossing

Stage 7, 28 October 2026. Implementation contract, not an adopted standard or independent engineering approval. Runtime method ID: `assessment-1`; criterion configuration format: 1. [Product requirements](../../Product/PyleMetrics_PRD.md) and [source-review boundary](../../references/PyleMetrics_Source_Review.md) control scope. No universal numeric project limits are supplied.

## Inputs and selection

Each immutable assessment freezes an analysis revision, the selected criterion IDs/revisions, raw source lineage and the pile/test context at that analysis activity. SWL comes from the execution's frozen test configuration where available. Diameter comes from its linked pile at the analysis cutoff. Later amendments make review stale. Criterion selections are tied to a specific analysis revision; reselect/reapprove after changing that selection.

All comparisons use normalized unrounded Decimal values; derived arithmetic uses a 50-digit context, consistent with the existing measurement kernels. Source strings remain unchanged in the frozen evidence. Gross movement retains test-wide baselines. Actual measured load is required for engineering comparisons; a target fallback cannot satisfy that evidence requirement. Source warnings, quality exceptions and chronology uncertainty remain separate findings.

Each configured applicable criterion requires local approval, source/adoption reference, applicability/basis, minimum evidence count, explicit operator and the appropriate entered limit/fraction. Missing configuration yields `not_evaluated`; incompatible, incomplete or stale evidence yields `inconclusive`. Draft/not-applicable criteria never become implicit acceptance limits. `satisfactory`/`unsatisfactory` describes only that configured performance criterion. Aggregate configured performance is unsatisfactory when an established applicable criterion fails, satisfactory only when every selected applicable performance criterion is satisfactory, otherwise inconclusive/not evaluated. There is no overall-test-pass Boolean.

## Quantities

| Type | Selection and definition | Units / evidence |
|---|---|---|
| SWL settlement | Explicit loading/peak stage whose target equals frozen SWL; reviewed endpoint or maximum observed mean within that stage | mm; complete stage, minimum valid observations, measured load within entered target tolerance |
| Stage settlement | Explicit stage and endpoint/maximum rule | mm; same evidence requirements |
| Maximum-load movement | Explicit maximum-target loading/peak stage; endpoint or maximum mean | mm; maximum applied actual load is separately reported, never ultimate capacity |
| Residual | Reviewed endpoint of explicit zero-recovery stage; initial zero is refused | gross mm; complete stage, actual zero within entered tolerance |
| Recovery | Selected complete same-cycle peak preceding the selected complete zero-recovery stage, minus residual; endpoint/maximum rule applies to peak | signed mm; minimum count in both stages, matching active channel sets and actual loads within entered target tolerances |
| Within-stage movement | Last minus first mean in an explicitly selected acquired-time window | signed mm; same stage, no missing/excluded interior evidence, matching active channel sets |
| Within-stage rate | Window signed movement divided by actual elapsed acquisition minutes | mm/min; strictly increasing aware acquisition times, entered minimum duration/count and measured target/constancy tolerances |
| Sustained rapid movement | Every consecutive signed interval rate in a valid same-stage constant-load window must be at least the entered positive alert rate | mm/min; at least three observations structurally, or a larger configured minimum. Displayed comparison value is the minimum consecutive rate. Average window rate remains evidence. Alert only, never exact capacity or proof of plunging |

The user supplies the load tolerance and minimum duration; neither is a hidden universal constant. Superseded original readings remain preserved but are omitted from an effective window. Analytical exclusions/missing channels inside the window are gaps, not silently interpolated or zero-filled. Known clock/sleep/restart uncertainty makes sustained-rate evaluation inconclusive. No comparison uses entry/save time as acquisition time.

## Diameter fraction

The user explicitly supplies fraction `f` (greater than zero and at most 1). Threshold is `f * measured diameter_mm`. Choose either raw measured loading observations or the saved loading representatives, optionally restricted to a cycle. Initial/loading/reloading/peak branches are eligible; unloading/recovery are excluded. No target fallback, zero-filling of missing gauges, unreviewed row repair or load sorting is introduced. A source mean using a documented reduced-channel policy retains its quality exception and original channel set.

Scan in the analysis's labelled order and retain the first eligible observed movement at or above the threshold, its actual load, reading/cycle/stage and acquisition time. A compatible lower bracket requires an adjacent valid earlier observation below the threshold, the same cycle and contiguous loading branches, no missing/excluded stage evidence, and nondecreasing actual load. No bracket is manufactured across unloading/recovery, cycles, missing evidence or a load reversal. Unknown historical dates retain explicit source-order qualification; no absolute chronology is inferred. No interpolation or exact ultimate failure estimate is implemented.

When coverage is complete and all eligible measured movements are below the threshold, return `not_reached`. Missing coverage/counts yields `inconclusive`; an observed crossing can still be reported factually with its coverage restrictions and unavailable lower bracket. Preserve the observed maximum's reading ID even for a non-crossing finding. Neither non-crossing nor maximum applied load establishes test acceptance or ultimate capacity.

The synthetic 450 mm / 38.10 mm regression explicitly adopts `f=0.10`: the threshold is 45 mm and is not reached. Performance remains not evaluated when no performance criterion is configured. A separate reference-report classification may say unsatisfactory; it cannot change this numerical finding and is not independent validation.

## Independent dimensions and provenance

Execution state is reconstructed from saved physical events without starting a clock. Data quality is adequate/exceptions/insufficient based on available numerical evidence and warnings. Protocol adherence covers recorded schedule slots (early and late acquisitions are both deviations without an invented grace window), physical stage closure and saved same-cycle turnaround only. Historical physical adherence remains unverified. Turnaround uses peak-observation completion and actual unloading-begun events, not the next target reading. An overrun is procedural, not geotechnical failure. Even `meets_reviewed_plan` does not certify adopted-standard conformity.

Failure interpretation, configured performance and local review state remain independent. Local draft/checked/issued/superseded records require attribution, reason and separate-outcomes acknowledgement; they are not authenticated professional signatures. Review order follows explicit prior-record links rather than wall-clock sorting; missing links or forks refuse issue. Analyst edits and qualitative/reference comments remain separate from verbatim generated numerical text. Issue does not convert inconclusive/unsatisfactory results into acceptance.

Tangent/disproportionate-response fitting, automatic remedial design and exact ultimate capacity are **unavailable**. No fit windows or intersections are computed. Independent engineering validation is explicitly unperformed. Automated arithmetic/evidence tests and reference-report comparison are different kinds of evidence; neither substitutes for independent review. [Actual Stage 7 checks](../../implementation/stages/prompt-7.md).
