$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Force -Path 'offline_results' | Out-Null
Get-ChildItem 'examples/inputs/*.json' | Sort-Object Name | ForEach-Object {
    $output = Join-Path 'offline_results' ($_.BaseName + '_output.json')
    Write-Host "Running offline demo for $($_.Name)"
    python main.py --input $_.FullName --output $output --mode offline-demo
    if ($LASTEXITCODE -ne 0) { throw "Execution failed for $($_.Name)" }
}
Write-Host 'All 10 offline demo runs completed. These are NOT live AvalAI runs.'
