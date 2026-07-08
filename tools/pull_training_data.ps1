param(
    [string]$AdbPath = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe",
    [string]$PackageName = "com.visuall.app",
    [string]$PythonPath = ""
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $AdbPath)) {
    throw "ADB nao encontrado em: $AdbPath"
}

$projectRoot = Split-Path -Parent $PSScriptRoot
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outDir = Join-Path $projectRoot "training_exports\visuall_training_$timestamp"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$deviceLines = & $AdbPath devices
$hasDevice = $deviceLines | Where-Object { $_ -match "`tdevice$" }
if (-not $hasDevice) {
    throw "Nenhum celular liberado no ADB. Conecte o aparelho e aceite a autorizacao USB."
}

$files = @(
    "visuall_libras_phone_dataset.csv",
    "visuall_libras_dynamic_phone_dataset.csv"
)

$copied = @()
foreach ($file in $files) {
    $content = & $AdbPath exec-out run-as $PackageName cat "files/$file" 2>$null
    $joined = ($content -join "`n").Trim()
    if ($LASTEXITCODE -eq 0 -and $joined -and -not $joined.StartsWith("cat:")) {
        $dest = Join-Path $outDir $file
        [System.IO.File]::WriteAllLines($dest, $content)
        $copied += $dest
    }
}

if ($copied.Count -eq 0) {
    Write-Host "Nenhum dado encontrado ainda. Calibre letras no app antes de puxar os arquivos."
    Write-Host "Pasta criada: $outDir"
    exit 0
}

$summaryScript = Join-Path $PSScriptRoot "summarize_training_data.py"
if (Test-Path -LiteralPath $summaryScript) {
    $pythonCandidates = @()
    if ($PythonPath) { $pythonCandidates += $PythonPath }
    $pythonCandidates += "python"
    $pythonCandidates += "py"
    $pythonCandidates += "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

    foreach ($candidate in $pythonCandidates) {
        try {
            & $candidate $summaryScript $outDir
            if ($LASTEXITCODE -eq 0) { break }
        } catch {
            continue
        }
    }
}

Write-Host ""
Write-Host "Dados exportados para:"
Write-Host $outDir
