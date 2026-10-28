# Criteria and results review

Open a project with a saved [analysis snapshot](stage6_analysis.md), then select **Results & Review**. This stage adds configurable evidence assessment and local attributed review. It supplies no numeric project acceptance limits and never controls physical load.

## Criteria registry

Select the saved analysis, enter a criterion name and choose the quantity. The form shows the relevant fields for that quantity. Enter source/adoption reference, applicability and approval basis. Start as draft if configuration is incomplete. Local approved status means the configuration was attributed to the entered author; it is not standards approval or independent validation.

Select the explicit stage/cycle and endpoint versus maximum rule where applicable. SWL requires the loading stage matching the frozen test SWL. Maximum-load movement requires a maximum-target loading stage. Residual requires zero recovery, not initial zero; recovery also requires a preceding same-cycle peak. Enter the limit in the displayed units, comparison operator, minimum valid observation count and load tolerance in kN. The application does not substitute a target for measured load.

For creep/rate/rapid alerts, choose first and last acquired reading IDs in one stage, enter minimum duration in minutes and measured target/constancy tolerance in kN. Missing/excluded interior data, changing gauge sets, unknown/reversed times or load drift make the comparison inconclusive. The rapid alert requires at least three observations and every interval rate to reach the entered positive threshold; it does not establish plunging failure or exact capacity.

For diameter fraction, explicitly enter the fraction (for example 0.10 only if adopted), minimum observation count, measured loading path and optional cycle. No fraction is prefilled. The linked measured pile diameter and threshold appear in the assessment. Crossing retains measured point/bracket evidence; no interpolation or exact capacity is generated. With missing coverage, the result can be inconclusive even if available values remain below the threshold.

Enter author and save. A correction needs a revision reason and preserves the earlier criterion. The criterion's saved analysis revision remains explicit. Changing analysis selections requires reselecting/reviewing the criterion. **Generate criterion PDF** uses the saved activity, not unsaved form text.

## Assessment and comments

Select the criterion revisions to include, enter assessment name/analyst and preview. No selected criteria means not evaluated. Six dimensions remain separate: execution, data quality, recorded protocol adherence, configured performance, failure interpretation and local review state. A satisfactory configured criterion does not automatically approve the whole test. Missing limits remain missing.

The synthetic regression illustrates 450 mm diameter with 38.10 mm observed maximum: an explicitly configured 0.10D threshold is 45 mm and is not reached. This alone cannot pass the test or set ultimate failure load. A 181-second turnaround against 180 seconds is a procedural deviation. Maximum observed applied load is separately reported with its reading ID.

Save the assessment to freeze the analysis, criteria, results and generated comments. Use the separate analyst/qualitative text fields for interpretation. Reference-report source/classification and independent-validation evidence reference are separate fields; they cannot overwrite numerical outcomes. Independent validation is labelled unverified by this application. **Save analyst edits without regenerating comments** appends a draft revision and retains generated text verbatim. **Save / rebuild assessment** recalculates from the selected current saved sources. Revision reason is required for changes.

Tangent/disproportionate-response fitting is explicitly unavailable. Basic comments, PDFs and local review still work. No online AI, exact capacity fit or automatic remedial recommendation is used.

## Review, issue and reports

Select the saved assessment and review its six outcomes. Enter local actor, role and reason/restrictions, acknowledge the separate outcomes, then record **checked**. Record **issued** as a separate attributed action. A stale dependency cannot be checked/issued. A checked/issued assessment's text is frozen; make a new named assessment when further interpretation is needed, and explicitly supersede the previous record as appropriate. Existing records and issued PDFs remain unchanged.

Issue can document an inconclusive or unsatisfactory finding without changing its outcome. Local role labels are not authenticated signatures. Select the appropriate review-history item before **Generate saved assessment/review PDF**; no history item generates the saved assessment draft. **Reports** provides background job completion/failure, native Preview, Save As and central immutable register. The generic PDF Issue action cannot bypass the assessment's issued review record, stale dependencies or superseded state. Existing issued PDFs remain available for Preview/Save As. A new draft copy of an old review labels both its selected cutoff state and current local state.

Source/analysis/criterion amendments show **STALE** on refresh/entry to this route. Saved comments and PDFs never silently recompute; rebuild/review a new revision. Reopening and backup/restore preserve criteria, assessment edits, issue history and registered artifacts. See [method/evidence definitions](../engineering/methods/assessment-1.md) and [Stage 7 verification](../implementation/stages/prompt-7.md).
