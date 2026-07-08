param(
    [string]$ModelDir = "",
    [switch]$Apply
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$assetsDir = Join-Path $projectRoot "app\src\main\assets"
$backupRoot = Join-Path $projectRoot "model_backups"

if (-not $ModelDir) {
    $latest = Get-ChildItem -Directory -Path (Join-Path $projectRoot "model_exports") -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like "body_retrain_*" } |
        Sort-Object LastWriteTime |
        Select-Object -Last 1
    if ($latest) { $ModelDir = $latest.FullName }
}

if (-not $ModelDir -or -not (Test-Path -LiteralPath $ModelDir)) {
    throw "Pasta de modelo de corpo nao encontrada. Informe -ModelDir."
}

$required = @("body_model.tflite", "body_labels.txt")
foreach ($file in $required) {
    if (-not (Test-Path -LiteralPath (Join-Path $ModelDir $file))) {
        throw "Arquivo obrigatorio faltando: $file"
    }
}

Write-Host "Modelo de corpo pronto:"
Write-Host $ModelDir

if (-not $Apply) {
    Write-Host ""
    Write-Host "Nenhum arquivo do app foi alterado. Use -Apply para instalar."
    exit 0
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path $backupRoot "body_assets_$timestamp"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

foreach ($file in $required) {
    $current = Join-Path $assetsDir $file
    if (Test-Path -LiteralPath $current) {
        Copy-Item -LiteralPath $current -Destination (Join-Path $backupDir $file) -Force
    }
    Copy-Item -LiteralPath (Join-Path $ModelDir $file) -Destination $current -Force
}

Write-Host ""
Write-Host "Modelo de corpo instalado em app/src/main/assets."
Write-Host "Backup criado em:"
Write-Host $backupDir
