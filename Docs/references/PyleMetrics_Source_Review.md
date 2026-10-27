# PyleMetrics - Source review and implementation decisions

Date: 27 October 2026. Read-only inspection of two workbooks and a 42-page PDF. Workbook cells/formulas, cached values, chart ranges and relevant PDF text were inspected. Physical PDF pages 8, 22, 23, 25 and 26 were rendered and visually reviewed; relevant page 9 text was also inspected. This is requirements analysis, not validation of the original tests or blanket standards compliance.

Source confidentiality: the PDF is marked Company Use Only. User authorized study for this task; do not assume permission to publish original files, client datasets, signatures, logos or case details. Keep this detailed mapping private unless separately cleared.

## 1. Source identity

| File | Size | SHA256 |
|---|---:|---|
| Arowojobe PLT Field Data Sheet.xlsx | 107920 bytes | 8695c406ed18306a7fde617e70fecf5fdf7f5969c54349b013c617ca2be53b23 |
| CHARVET PLT.xlsx | 21975 bytes | a7e2bc6891cde637cab241338dc03ee9f296e0fe2da01dba76d228cc27c7a7ce |
| UPDATED Pile_Load_Test_Report_ldraft_Block_A_11.9.26.pdf | 4502905 bytes | 2c1411a9855b748b88eab6c2a95cd5577da566bde05d01b83dfa0155b19aacc6 |

Original files were not modified. The paths are user-supplied Desktop/Found/PyleMetrics references; portable specifications should not depend on those machine-specific paths.

## 2. Arowojobe workbook

Seven sheets: `P110 AROWOJOBE`, `loadVsettlement`, `Direct load V Settlement`, `TP 1 - loadVsettlement`, `TP 1-Direct Load vs Settlement`, `TP 2 - loadVsettlement`, `TP 2-Direct Load vs Settlement`.

The field-record sheet has 89 rows and up to 14 columns. B10:K10 contains Date, Time, Load, Pressure, Load %, four gauges and average settlement. C1:F2 includes SWL, a ULT helper and conversion coefficient. The field header includes project, jack/pump, gauge count, supervisor, pile ID, diameter and depth.

### Timing and formulas

- C14 adds five minutes to C13; C15 adds ten minutes to C14; C16 adds fifteen minutes to C15. Thus gaps 5/10/15 resolve to elapsed 5/15/30, not elapsed 5/10/15.
- Rows 36:44 illustrate short unloading holds with successive five-minute readings.
- C46:C49 uses successive 5/10/15/30 gaps after the zero-load arrival C45, giving elapsed 5/15/30/60.
- Similar zero-recovery pattern appears in C86:C89.
- K13 averages G13:J13: (0.243+0.781+0.583+0.390)/4 = 0.49925 mm. Use as an arithmetic regression example, not proof of actual pile performance.
- E36 uses D36*$D$2, with D2=0.2165 and pressure labelled bar. Therefore the coefficient is used as bar per kN, not kN per bar. At 150 kN it produces 32.475 bar. Early manually entered pressures differ slightly from later formula results; preserve rather than overwrite them.

### Source inconsistencies

- Sheet title says P110, but G5 says TEST PILE P38. Chart tables must not automatically attach to that raw record.
- F1 is D1*2.5, cached 500, whereas G6 describes SWL 200 kN and ULT 300 kN. Store these original values, flag disagreement and ask for the intended maximum test load. Neither ULT label proves interpreted ultimate resistance.
- The `loadVsettlement` table M6:N23 contains values such as 0.598/0.616/0.922 mm that match the PDF's P110 summary rather than the first sheet's much larger readings. Do not regenerate those charts from the raw field sheet and claim identical source data.
- Blank calendar dates and Excel time values continuing into 1900-01-01 require actual test dates before absolute chronology can be asserted. Store tentative chronology with explicit uncertainty if imported without that information.
- The source's DATE column also contains interval-like numbers (5,10,15 and 60) and an anomalous B13=840. Treat fields by context and mapping, not header name alone.

### Graph meanings

Both charts are native XY scatter charts with applied load on X and settlement on Y. Full graph references `loadVsettlement!M6:M23` / N6:N23. Direct graph references M6:M16 / N6:N16 on `Direct load V Settlement`; only M6:N12 is populated in the inspected table.

Full graph retains the load/unload/reload sequence. Direct graph has 0,50,100,150,200,250,300 kN and chooses 0.616 mm at 200 kN from later reloading, instead of first-cycle 0.598. This supports an explicit loading-only composite selection policy, not a second gauge calculation or an automatically smoothed virgin-loading curve.

## 3. CHARVET workbook

One sheet `Sheet1`, 115 rows and 13 columns. Header identifies project/location, pile P37, equipment, 600 mm diameter, 12 m length, four digital gauges, ASTM label, SWL 500 kN and source maximum-test label 750 kN.

Columns A:K contain date/time, load, pressure MPa, load %, four gauges, settlement and differential. The source records 25% increments to 150% then unloads to zero.

- First positive-load row 10 is at 14:41; row 11 is 14:50 followed by ten-minute clock-aligned times through 15:40. The observed hold spans 59 minutes from first target reading, not exactly 60 minutes. Keep planned duration and observed data distinct.
- Maximum-load first reading at row 50 is 19:41; rows 57:67 add approximately hourly observations through 07:40 the next day. Do not infer a universally required ASTM twelve-hour hold from this single example.
- Source unloading records also use ten-minute clock-aligned observations through zero load. This differs from the user's requested five-minute unloading and 5/10/15/30 zero-load gaps. Preserve historical imports; create a separately named user project variant for future tests.
- F10:I10 mean = 0.0475 mm. F56:I56 mean = 2.6025 mm. F115:I115 mean = 1.6000 mm.
- Many intermediate J values are blank even though gauges are populated. Recalculate available observations from the gauges in derived fields, retaining the original blank/calculated/hardcoded source cells separately.
- J18 is 0.143 displayed from a four-gauge average of 0.1425; K24 is 0.022 from displayed endpoint differences, whereas exact mean difference is 0.0225. Preserve precision and distinguish source rounding from calculated results.
- K91 uses J85-J91 for recovery while some loading differences use last-first. Expose consistent signed change and separately labelled recovery magnitude in PyleMetrics.
- B103 contains `12:00am` between 11:50am and 12:10pm on the same date. This is a likely AM/PM entry error. Flag and require a correction decision; do not automatically rewrite original evidence.

## 4. PDF timing confirmation

Use physical PDF page numbers because the document's printed numbering differs.

| Location | Observation | Product decision |
|---|---|---|
| Page 8, P110 25% hold | 14:00,14:05,14:15,14:30 | Successive gaps 5,10,15; elapsed 0,5,15,30 |
| Page 8, first unloading | 21:35 last peak hold record, 21:38 first unloading target reading | Consistent with maximum three-minute user rule; record actual physical unloading start separately |
| Page 9, zero load | 22:10,22:15,22:25,22:40,23:10 | Successive gaps 5,10,15,30; elapsed 0,5,15,30,60 |
| Page 9, reloading | 23:56,00:01,00:11,00:26 | Same successive gaps across midnight; preserve full dates |
| Page 25, schedule | 30-min intermediate loading,360-min at100%/150%,10-min short unloading,60-min zero recovery | Source-derived Arowojobe starter profile, editable reviewed project plan |

The user's instruction to confirm timing from the PDF is satisfied by these rows. Initial zero-load observation is listed as 10 minutes in the schedule. The source's gap before the second loading cycle is a separate inter-cycle rest, not a same-cycle loading-to-unloading turnaround obligation.

## 5. PDF result interpretation and boundaries

Physical page 22 contains tabulated cycle summaries. Page 23 calls P110, P135, P77 and P33 satisfactory and P29 unsatisfactory. It describes large movement/residual deformation, possible plunging/continued movement at sustained load, a 10%-diameter criterion, disproportionate response and tangent intersections.

For P29: diameter 450 mm; selected first-cycle SWL settlement 19.38 mm; maximum-test-load settlement 38.10 mm at 300 kN; final residual approximately 35.47 mm. Ten percent diameter is 45 mm. Therefore the listed maximum is below the diameter threshold, while the report's engineering judgement is still unsatisfactory. An exact numeric ultimate failure load is not established by this comparison.

Implementation implications:

- Do not collapse test completion, procedure deviations, serviceability criteria and ultimate failure interpretation into one pass/fail Boolean.
- Provide satisfactory/unsatisfactory against explicitly configured applicable limits, plus incomplete/not evaluated/inconclusive outcomes.
- Show large/disproportionate movement flags and a reviewed qualitative conclusion separately from a numeric capacity estimate.
- If diameter crossing is absent, report criterion not reached rather than infer a pass or define maximum test load as failure load.
- The reference does not provide a universal SWL/residual settlement limit sufficient to automatically reproduce all its conclusions. Reviewer/project criteria are required; comparison to this report is not a substitute.
- Tangent methods require documented point/window choice and fit checks; an arbitrary two-line intersection is not independent capacity validation.

## 6. Additional report-quality observations

- Page 22 P33A maximum is 12.30 mm; page 23 narrative says 12.20 mm, while some IDs use P33. Flag identity/value differences rather than adopt whichever text is convenient.
- The PDF field sheet pressure heading says MPa while values numerically resemble the workbook's bar scale. Require explicit pressure-unit/calibration confirmation.
- Cover/document headers have inconsistent document-code references and pagination. Use a single app-generated metadata source for report headers, history and page numbering.
- Page 26 shows settlement increasing downwards and load at the top, useful conventions for the default graphs. Printed chart labels may contain project-name remnants; new reports derive identity from selected test records rather than copied template text.
- The PDF recommendations and company signature are historical content, not automated product instructions or permission to reuse signatures/logos.

## 7. Verification fixtures to derive safely

Use independent arithmetic and synthetic equivalents in Git. The private raw source may be used locally for compatibility testing with permission, but is not public sample data by default.

1. Gap conversion 5/10/15 -> 300/900/1800 seconds; zero recovery -> 300/900/1800/3600 seconds.
2. Four-gauge means 0.49925,0.0475,2.6025 and1.6000 mm, with source-coordinate provenance.
3. Arowojobe explicit pressure 150*0.2165 =32.475 bar; 10 bar =1 MPa, separate from unresolved original unit label.
4. Midnight elapsed-time preservation and explicit detection of CHARVET B103 inconsistency.
5. Full/direct curve selection IDs and residual retention.
6. A synthetic diameter450/settlement38.10 case must not report that45 mm was reached or automatically classify full test success.

No original workbook or PDF was changed. No new engineering capacity, standard compliance or client acceptance is certified by this review.
