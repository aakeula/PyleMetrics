$ErrorActionPreference = 'Stop'
$excel = $null
$book = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $book = $excel.Workbooks.Open((Join-Path (Get-Location) 'output/spike/synthetic-spike.xlsx'), 0, $true)
    $before = $book.Worksheets.Item(1).Range('E12').Value2
    $excel.CalculateFullRebuild()
    $after = $book.Worksheets.Item(1).Range('E12').Value2
    $charts = $book.Worksheets.Item(1).ChartObjects().Count
    $book.Worksheets.Item(1).ExportAsFixedFormat(0, (Join-Path (Get-Location) 'output/spike/excel-print.pdf'))
    if ([Math]::Abs($before - 0.24) -gt 0.000000001 -or [Math]::Abs($after - 0.24) -gt 0.000000001 -or $charts -ne 1) { throw 'Excel formula or native chart check failed' }
    @{ ExcelVersion=$excel.Version; Before=$before; After=$after; NativeCharts=$charts } | ConvertTo-Json | Set-Content output/spike/excel-check.json
} finally {
    if ($null -ne $book) { $book.Close($false) }
    if ($null -ne $excel) { $excel.Quit() }
}
