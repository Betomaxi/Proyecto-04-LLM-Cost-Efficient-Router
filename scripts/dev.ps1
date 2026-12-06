param(
    [Parameter(Position = 0)]
    [ValidateSet("install", "run", "test", "benchmark", "load-test")]
    [string]$Command = "run",
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$Arguments
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Python = Get-Command python -ErrorAction SilentlyContinue
if (-not $Python) {
    throw "Python 3.11 or newer is required and must be available as 'python'."
}

$DevScript = Join-Path $PSScriptRoot "dev.py"
$Forwarded = @($DevScript, $Command) + $Arguments
& $Python.Source @Forwarded
if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}
