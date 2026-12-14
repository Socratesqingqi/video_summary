$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot 'frontend')
try {
    if (!(Test-Path -LiteralPath 'node_modules')) {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    }
    & npm.cmd run dev -- --host 127.0.0.1
    if ($LASTEXITCODE -ne 0) { throw 'Frontend failed; inspect the error above.' }
} finally {
    Pop-Location
}
