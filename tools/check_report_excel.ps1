param([string]$Workbook='output/stage8-review2/complete.xlsx',[string]$Output='output/stage8-review2')
$ErrorActionPreference='Stop'
$excel=$null
$book=$null
try {
    $excel=New-Object -ComObject Excel.Application
    $excel.Visible=$false
    $excel.DisplayAlerts=$false
    $book=$excel.Workbooks.Open((Join-Path (Get-Location) $Workbook),0,$true)
    $sheet=$book.Worksheets.Item('Field Record')
    $row=5
    while ($row -le $sheet.UsedRange.Rows.Count -and $sheet.Range("K$row").Value2 -ne 38.10) {$row++}
    if ($row -gt $sheet.UsedRange.Rows.Count) {throw 'Expected synthetic endpoint not found'}
    $before=$sheet.Range("K$row").Value2
    $formula=$sheet.Range("K$row").Formula
    $excel.CalculateFullRebuild()
    $after=$sheet.Range("K$row").Value2
    if ([Math]::Abs($before-38.10)-gt 0.000000001 -or [Math]::Abs($after-38.10)-gt 0.000000001) {throw 'Excel formula/cache disagreement'}
    $sheet.Range("G$row").Value2=39.10
    $excel.CalculateFullRebuild()
    $changed=$sheet.Range("K$row").Value2
    if ([Math]::Abs($changed-38.35)-gt 0.000000001) {throw 'Excel did not recalculate a changed gauge input'}
    $sheet.Range("G$row").Value2=38.10
    $excel.CalculateFullRebuild()
    $charts=@()
    foreach ($name in @('Load-Settlement','Direct Loading')) {
        $chart=$book.Worksheets.Item($name).ChartObjects().Item(1).Chart
        if (-not $chart.Axes(2,1).ReversePlotOrder) {throw 'Excel settlement axis is not downward'}
        if ($chart.Axes(1,1).TickLabelPosition -ne -4134) {throw 'Excel load labels are not on the low-value side of reversed settlement'}
        $charts+=@{Sheet=$name;Series=$chart.SeriesCollection().Count;YDown=$chart.Axes(2,1).ReversePlotOrder;XLabels=$chart.Axes(1,1).TickLabelPosition;FirstSeries=$chart.SeriesCollection().Item(1).Formula}
    }
    $pdf=Join-Path (Get-Location) (Join-Path $Output 'excel-worksheet-print.pdf')
    $book.ExportAsFixedFormat(0,$pdf)
    $printStatus=if(Test-Path -LiteralPath $pdf){'Produced; inspect separately'}else{'UNVERIFIED: Excel returned without producing a PDF'}
    @{ExcelVersion=$excel.Version;Formula=$formula;CacheBefore=$before;AfterRebuild=$after;ChangedGaugeMean=$changed;Charts=$charts;WorksheetPrint=$printStatus} | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $Output 'excel-report-check.json')
    Write-Output $printStatus
} finally {
    if($null -ne $book){$book.Close($false)}
    if($null -ne $excel){$excel.Quit()}
}
