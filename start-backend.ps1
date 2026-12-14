$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python)) {
    throw 'Create .venv and install requirements-dev.txt first. See README.'
}
$envFile = Join-Path $root 'backend\.env'
if (!(Test-Path -LiteralPath $envFile)) {
    $bytes = New-Object byte[] 48
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $secret = [Convert]::ToBase64String($bytes)
    $template = Get-Content -LiteralPath (Join-Path $root 'backend\.env.example') -Raw
    [IO.File]::WriteAllText($envFile, $template.Replace('replace-with-a-random-secret', $secret), [Text.UTF8Encoding]::new($false))
}
Push-Location (Join-Path $root 'backend')
try {
    & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
    if ($LASTEXITCODE -ne 0) { throw 'Backend failed; inspect the error above.' }
} finally {
    Pop-Location
}
