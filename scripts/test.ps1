<#
.SYNOPSIS
    Executa a suíte de testes automatizados (pytest) usando o ambiente virtual .venv.
#>
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$PytestArgs
)

$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$PythonExe = Join-Path $RepoRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "[ERRO] Python do .venv não encontrado em $PythonExe" -ForegroundColor Red
    exit 1
}

& $PythonExe -m pytest tests -v @PytestArgs
exit $LASTEXITCODE
