param(
    [ValidateSet('cli','gui','test','demo')][string]$Task = 'gui',
    [string]$Python = ''
)
$ErrorActionPreference = 'Stop'
if (-not $Python) {
    $candidates = @()
    $pathPython = Get-Command python -ErrorAction SilentlyContinue
    if ($pathPython) { $candidates += $pathPython.Source }
    $candidates += @(
        (Join-Path $env:USERPROFILE 'miniconda3\python.exe'),
        (Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'),
        'D:\Soft\MiniConda\python.exe'
    )
    foreach ($candidate in $candidates) {
        if (-not (Test-Path -LiteralPath $candidate)) { continue }
        if ($Task -eq 'gui') {
            try {
                $probe = & $candidate -c 'import tkinter as t; r=t.Tk(); r.withdraw(); r.destroy()' 2>&1
                if ($LASTEXITCODE -ne 0) { continue }
            } catch { continue }
        }
        $Python = $candidate
        break
    }
    if (-not $Python) { throw 'Python 3.9+ not found. GUI additionally requires working Tk. Use -Python <path>.' }
}
$env:PYTHONIOENCODING = 'utf-8'
Push-Location $PSScriptRoot
try {
    if ($Task -in @('cli','gui')) { & $Python -B main.py --ui $Task }
    elseif ($Task -eq 'test') { & $Python -B -m unittest discover -s tests -v }
    else { & $Python -B main.py --script samples/demo_commands.txt }
    if ($LASTEXITCODE -ne 0) { throw 'Program exited with an error.' }
} finally { Pop-Location }
