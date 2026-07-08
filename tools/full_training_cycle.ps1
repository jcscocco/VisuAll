param(
    [string]$AdbPath = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe",
    [string]$PackageName = "com.visuall.app",
    [string]$PrototypeDir = "C:\Users\julio\Downloads\Codes\Tudo\Tudo",
    [string]$PythonPath = "",
    [int]$PhoneWeight = 4
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot

function Get-LatestDirectory {
    param(
        [string]$BasePath,
        [string]$Pattern
    )

    Get-ChildItem -Directory -Path $BasePath -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like $Pattern } |
        Sort-Object LastWriteTime |
        Select-Object -Last 1
}

function Test-TrainingData {
    param([System.IO.DirectoryInfo]$TrainingDir)

    if (-not $TrainingDir) { return $false }
    $files = @(
        (Join-Path $TrainingDir.FullName "visuall_libras_phone_dataset.csv"),
        (Join-Path $TrainingDir.FullName "visuall_libras_dynamic_phone_dataset.csv")
    )
    foreach ($file in $files) {
        if ((Test-Path -LiteralPath $file) -and ((Get-Item -LiteralPath $file).Length -gt 0)) {
            return $true
        }
    }
    return $false
}

Write-Host "1/4 Puxando amostras do celular..."
$pullArgs = @(
    "-ExecutionPolicy", "Bypass",
    "-File", (Join-Path $PSScriptRoot "pull_training_data.ps1"),
    "-AdbPath", $AdbPath,
    "-PackageName", $PackageName
)
if ($PythonPath) {
    $pullArgs += @("-PythonPath", $PythonPath)
}
& powershell @pullArgs

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$trainingRoot = Join-Path $projectRoot "training_exports"
$trainingDir = Get-LatestDirectory -BasePath $trainingRoot -Pattern "visuall_training_*"

if (-not (Test-TrainingData -TrainingDir $trainingDir)) {
    Write-Host ""
    Write-Host "Nenhuma amostra encontrada ainda."
    Write-Host "Abra o app, use CALIBRAR, salve algumas letras e rode este script de novo."
    exit 0
}

Write-Host ""
Write-Host "2/4 Resumo das amostras:"
$summaryPath = Join-Path $trainingDir.FullName "training_summary.txt"
if (Test-Path -LiteralPath $summaryPath) {
    Get-Content -LiteralPath $summaryPath
} else {
    Write-Host "Resumo ainda nao gerado."
}

Write-Host ""
Write-Host "3/4 Retreinando modelos..."
$retrainArgs = @(
    "-ExecutionPolicy", "Bypass",
    "-File", (Join-Path $PSScriptRoot "retrain_phone_models.ps1"),
    "-TrainingDir", $trainingDir.FullName,
    "-PrototypeDir", $PrototypeDir,
    "-PhoneWeight", $PhoneWeight
)
if ($PythonPath) {
    $retrainArgs += @("-PythonPath", $PythonPath)
}
& powershell @retrainArgs

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$modelRoot = Join-Path $projectRoot "model_exports"
$modelDir = Get-LatestDirectory -BasePath $modelRoot -Pattern "phone_retrain_*"

if (-not $modelDir) {
    throw "Retreino terminou, mas nenhuma pasta de modelo foi encontrada."
}

Write-Host ""
Write-Host "4/4 Conferindo ONNX..."
$pythonCandidates = @()
if ($PythonPath) { $pythonCandidates += $PythonPath }
$pythonCandidates += (Join-Path $projectRoot "tools\training_env\Scripts\python.exe")
$pythonCandidates += "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$pythonCandidates += "python"
$pythonCandidates += "py"

$checked = $false
foreach ($candidate in $pythonCandidates) {
    try {
        & $candidate (Join-Path $PSScriptRoot "check_onnx_models.py") $modelDir.FullName
        if ($LASTEXITCODE -eq 0) {
            $checked = $true
            break
        }
    } catch {
        continue
    }
}

if (-not $checked) {
    Write-Host "Nao consegui conferir os ONNX automaticamente. Veja se a pasta gerou static_model.onnx e dynamic_model.onnx."
}

Write-Host ""
Write-Host "Diagnostico final:"
$evaluated = $false
foreach ($candidate in $pythonCandidates) {
    try {
        & $candidate (Join-Path $PSScriptRoot "evaluate_training_readiness.py") `
            --training-dir $trainingDir.FullName `
            --model-dir $modelDir.FullName
        if ($LASTEXITCODE -eq 0) {
            $evaluated = $true
            break
        }
    } catch {
        continue
    }
}

if (-not $evaluated) {
    Write-Host "Nao consegui gerar o diagnostico automaticamente."
}

Write-Host ""
Write-Host "Ciclo concluido."
Write-Host "Amostras usadas:"
Write-Host $trainingDir.FullName
Write-Host "Modelos gerados:"
Write-Host $modelDir.FullName
Write-Host ""
Write-Host "Importante: este script nao copia os modelos para app/src/main/assets automaticamente."
