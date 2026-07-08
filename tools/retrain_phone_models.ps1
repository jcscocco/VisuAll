param(
    [string]$TrainingDir = "",
    [string]$PrototypeDir = "C:\Users\julio\Downloads\Codes\Tudo\Tudo",
    [string]$PythonPath = "",
    [int]$PhoneWeight = 4
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
if (-not $TrainingDir) {
    $exports = Get-ChildItem -Directory (Join-Path $projectRoot "training_exports") -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like "visuall_training_*" } |
        Sort-Object LastWriteTime
    if ($exports) {
        $TrainingDir = $exports[-1].FullName
    } else {
        $TrainingDir = Join-Path $projectRoot "training_exports"
    }
}

$pythonCandidates = @()
if ($PythonPath) { $pythonCandidates += $PythonPath }
$pythonCandidates += (Join-Path $projectRoot "tools\training_env\Scripts\python.exe")
$pythonCandidates += (Join-Path $PrototypeDir "venv_novo\Scripts\python.exe")
$pythonCandidates += (Join-Path $PrototypeDir "venv\Scripts\python.exe")
$pythonCandidates += "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$pythonCandidates += "python"
$pythonCandidates += "py"

$python = $null
foreach ($candidate in $pythonCandidates) {
    try {
        & $candidate --version *> $null
        if ($LASTEXITCODE -eq 0) {
            $python = $candidate
            break
        }
    } catch {
        continue
    }
}

if (-not $python) {
    throw "Python nao encontrado. Informe -PythonPath apontando para um ambiente com scikit-learn e skl2onnx."
}

$baseStatic = Join-Path $PrototypeDir "dataset_mlp_estatico.npz"
$baseDynamic = Join-Path $PrototypeDir "dataset_mlp.npz"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outputDir = Join-Path $projectRoot "model_exports\phone_retrain_$timestamp"

& $python (Join-Path $PSScriptRoot "train_phone_models.py") `
    --training-dir $TrainingDir `
    --base-static $baseStatic `
    --base-dynamic $baseDynamic `
    --output-dir $outputDir `
    --phone-weight $PhoneWeight

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host ""
Write-Host "Saida do retreino:"
Write-Host $outputDir
