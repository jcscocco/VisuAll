param(
    [string]$Manifest = "body_exports\v_librasil_body_manifest.csv",
    [string]$OutputRoot = "body_exports\v_librasil_raw"
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$manifestPath = Join-Path $projectRoot $Manifest
$outputRootPath = Join-Path $projectRoot $OutputRoot

if (-not (Test-Path -LiteralPath $manifestPath)) {
    throw "Manifesto nao encontrado: $manifestPath"
}

New-Item -ItemType Directory -Force -Path $outputRootPath | Out-Null
$items = Import-Csv -LiteralPath $manifestPath

foreach ($item in $items) {
    $label = ($item.label -replace '[^\w-]', '_').ToUpperInvariant()
    $labelDir = Join-Path $outputRootPath $label
    New-Item -ItemType Directory -Force -Path $labelDir | Out-Null

    $name = if ($item.video_name) { $item.video_name } else { Split-Path $item.video_url -Leaf }
    $dest = Join-Path $labelDir $name
    if (Test-Path -LiteralPath $dest -and (Get-Item -LiteralPath $dest).Length -gt 1024) {
        Write-Host "OK existente: $label\$name"
        continue
    }

    Write-Host "Baixando: $label\$name"
    & curl.exe -L -A "Mozilla/5.0" $item.video_url -o $dest
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath $dest) -or (Get-Item -LiteralPath $dest).Length -le 1024) {
        Write-Warning "Falhou ou veio vazio: $($item.video_url)"
    }
}

Write-Host ""
Write-Host "Pasta final:"
Write-Host $outputRootPath
