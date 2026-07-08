param(
    [string]$ModelDir = "",
    [string]$PythonPath = "",
    [switch]$Apply
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$assetsDir = Join-Path $projectRoot "app\src\main\assets"
$backupRoot = Join-Path $projectRoot "model_backups"

if (-not $ModelDir) {
    $latest = Get-ChildItem -Directory -Path (Join-Path $projectRoot "model_exports") -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like "phone_retrain_*" } |
        Sort-Object LastWriteTime |
        Select-Object -Last 1
    if ($latest) {
        $ModelDir = $latest.FullName
    }
}

if (-not $ModelDir -or -not (Test-Path -LiteralPath $ModelDir)) {
    throw "Pasta de modelo nao encontrada. Informe -ModelDir."
}

$required = @(
    "static_model.onnx",
    "static_labels.txt",
    "dynamic_model.onnx",
    "dynamic_labels.txt"
)

foreach ($file in $required) {
    $path = Join-Path $ModelDir $file
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Arquivo obrigatorio faltando no modelo gerado: $file"
    }
}

$pythonCandidates = @()
if ($PythonPath) { $pythonCandidates += $PythonPath }
$pythonCandidates += (Join-Path $projectRoot "tools\training_env\Scripts\python.exe")
$pythonCandidates += "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$pythonCandidates += "python"
$pythonCandidates += "py"

$checked = $false
foreach ($candidate in $pythonCandidates) {
    try {
        & $candidate (Join-Path $PSScriptRoot "check_onnx_models.py") $ModelDir
        if ($LASTEXITCODE -eq 0) {
            $checked = $true
            break
        }
    } catch {
        continue
    }
}

if (-not $checked) {
    throw "Os modelos ONNX nao passaram na verificacao automatica."
}

Write-Host ""
Write-Host "Modelo pronto para instalar:"
Write-Host $ModelDir

if (-not $Apply) {
    Write-Host ""
    Write-Host "Nenhum arquivo do app foi alterado."
    Write-Host "Para instalar de verdade, rode novamente com -Apply."
    exit 0
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path $backupRoot "assets_$timestamp"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

foreach ($file in $required) {
    $current = Join-Path $assetsDir $file
    if (Test-Path -LiteralPath $current) {
        Copy-Item -LiteralPath $current -Destination (Join-Path $backupDir $file) -Force
    }
}

foreach ($file in $required) {
    Copy-Item -LiteralPath (Join-Path $ModelDir $file) -Destination (Join-Path $assetsDir $file) -Force
}

Write-Host ""
Write-Host "Modelos instalados em app/src/main/assets."
Write-Host "Backup criado em:"
Write-Host $backupDir
