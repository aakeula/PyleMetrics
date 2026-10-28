param([string]$Workbook = 'output/stage6-final-ui/analysis.xlsx', [string]$Output = 'output/stage6-final-ui')
$ErrorActionPreference = 'Stop'
$excel = $null
$book = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $book = $excel.Workbooks.Open((Join-Path (Get-Location) $Workbook), 0, $true)
    $sheet = $book.Worksheets.Item('View 1')
    $chart = $sheet.ChartObjects().Item(1).Chart
    $reversed = $chart.Axes(2, 1).ReversePlotOrder
    $topLabels = $chart.Axes(1, 1).TickLabelPosition
    if (-not $reversed -or $topLabels -ne -4127) { throw 'Analysis axes are not downward/top-labelled in Excel' }
    $direct = $book.Worksheets.Item('View 2')
    $idBefore = $direct.Range('B6').Value2
    $meanBefore = $direct.Range('D6').Value2
    $excel.CalculateFullRebuild()
    if ($idBefore -ne 'synthetic-s5-r2' -or [Math]::Abs($meanBefore - 0.616) -gt 0.000000001 -or $direct.Range('D6').Value2 -ne $meanBefore) { throw 'Excel selected-point correspondence failed' }
    $sheet.Activate()
    $null = $sheet.ChartObjects().Item(1).Activate()
    $chart.Refresh()
    Start-Sleep -Milliseconds 500
    $pdfPath = Join-Path (Get-Location) (Join-Path $Output 'excel-full-chart.pdf')
    $chart.ExportAsFixedFormat(0, $pdfPath)
    $pdfStatus = if (Test-Path -LiteralPath $pdfPath) { 'produced; inspect separately' } else { 'UNVERIFIED: Excel returned without producing a PDF file' }
    @{ ExcelVersion=$excel.Version; YDown=$reversed; XLabelPosition=$topLabels; ReloadID=$idBefore; MeanBefore=$meanBefore; MeanAfter=$direct.Range('D6').Value2; NativeSeries=$chart.SeriesCollection().Count; NativePdf=$pdfStatus } | ConvertTo-Json | Set-Content (Join-Path $Output 'excel-analysis-check.json')
    Write-Output $pdfStatus
} finally {
    if ($null -ne $book) { $book.Close($false) }
    if ($null -ne $excel) { $excel.Quit() }
}
