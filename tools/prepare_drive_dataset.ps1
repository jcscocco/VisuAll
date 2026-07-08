param(
    [string]$DriveRoot = "",
    [string]$PythonPath = "",
    [string]$Letters = "",
    [int]$LimitPerLetter = 0,
    [switch]$InventoryOnly,
    [switch]$CriticalOnly
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot

if (-not $DriveRoot) {
    $candidates = @(
        (Join-Path $projectRoot "drive_exports\VisuAll - FIAP Challenge"),
        (Join-Path $projectRoot "drive_exports\VisuAll"),
        (Join-Path $env:USERPROFILE "Downloads\VisuAll - FIAP Challenge"),
        (Join-Path $env:USERPROFILE "Downloads\VisuAll")
    )
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate) {
            $DriveRoot = $candidate
            break
        }
    }
}

if (-not $DriveRoot -or -not (Test-Path -LiteralPath $DriveRoot)) {
    Write-Host "Pasta local do Drive nao encontrada."
    Write-Host ""
    Write-Host "Baixe a pasta 'VisuAll - FIAP Challenge' do Google Drive e coloque em uma destas opcoes:"
    Write-Host "- $projectRoot\drive_exports\VisuAll - FIAP Challenge"
    Write-Host "- $env:USERPROFILE\Downloads\VisuAll - FIAP Challenge"
    Write-Host ""
    Write-Host "Ou rode informando o caminho:"
    Write-Host "powershell -ExecutionPolicy Bypass -File tools\prepare_drive_dataset.ps1 -DriveRoot `"C:\caminho\VisuAll - FIAP Challenge`""
    exit 0
}

function Resolve-Python {
    param([bool]$NeedsMedia)

    $driveEnvPython = Join-Path $projectRoot "tools\drive_env\Scripts\python.exe"
    if ($NeedsMedia -and (Test-Path -LiteralPath $driveEnvPython)) {
        return $driveEnvPython
    }

    $pythonCandidates = @()
    if ($PythonPath) { $pythonCandidates += $PythonPath }
    if ($NeedsMedia) {
        $pythonCandidates += (Join-Path $projectRoot "tools\drive_env\Scripts\python.exe")
        $pythonCandidates += "C:\Users\julio\Downloads\Codes\Tudo\Tudo\venv_novo\Scripts\python.exe"
        $pythonCandidates += "C:\Users\julio\Downloads\Codes\Tudo\Tudo\venv\Scripts\python.exe"
    }
    $pythonCandidates += (Join-Path $projectRoot "tools\training_env\Scripts\python.exe")
    $pythonCandidates += "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    $pythonCandidates += "python"
    $pythonCandidates += "py"

    foreach ($candidate in $pythonCandidates) {
        try {
            & $candidate --version *> $null
            if ($LASTEXITCODE -ne 0) { continue }
            if ($NeedsMedia) {
                & $candidate -c "import cv2, mediapipe" *> $null
                if ($LASTEXITCODE -ne 0) { continue }
            }
            return $candidate
        } catch {
            continue
        }
    }
    return $null
}

$python = Resolve-Python -NeedsMedia $false
if (-not $python) {
    throw "Python nao encontrado."
}

Write-Host "Inventariando pasta do Drive..."
& $python (Join-Path $PSScriptRoot "drive_dataset_inventory.py") $DriveRoot --output-dir (Join-Path $projectRoot "drive_reports")
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

if ($InventoryOnly) {
    exit 0
}

$pythonMedia = Resolve-Python -NeedsMedia $true
if (-not $pythonMedia) {
    Write-Host ""
    Write-Host "Nao encontrei um Python com OpenCV + MediaPipe para extrair landmarks."
    Write-Host "O inventario foi gerado, mas a importacao para CSV precisa dessas dependencias."
    Write-Host "Opcao recomendada: usar o venv do prototipo antigo ou instalar:"
    Write-Host "python -m pip install -r tools\requirements_drive_import.txt"
    exit 1
}

if ($CriticalOnly -and -not $Letters) {
    $Letters = "E,I,U,J,X"
}

Write-Host ""
Write-Host "Extraindo landmarks para CSV..."
$argsList = @(
    (Join-Path $PSScriptRoot "import_drive_landmarks.py"),
    $DriveRoot,
    "--output-dir",
    (Join-Path $projectRoot ("training_exports\visuall_training_drive_" + (Get-Date -Format "yyyyMMdd_HHmmss")))
)
if ($Letters) {
    $argsList += @("--letters", $Letters)
}
if ($LimitPerLetter -gt 0) {
    $argsList += @("--limit-per-letter", "$LimitPerLetter")
}

& $pythonMedia @argsList
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

$createdDir = $argsList[3]
$summaryScript = Join-Path $PSScriptRoot "summarize_training_data.py"
if (Test-Path -LiteralPath $summaryScript) {
    Write-Host ""
    Write-Host "Resumindo CSV importado..."
    & $python $summaryScript $createdDir
}
