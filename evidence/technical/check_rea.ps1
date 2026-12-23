# Check the actual REA installation without relying on the shell's Node 20.
# Environment changes below apply only to this PowerShell process and children.
$ErrorActionPreference = 'Stop'
$reaNode = 'C:\Users\<user>\AppData\Local\Programs\nodejs-v24.22.3\node.exe'
$reaEntry = 'C:\Users\<user>\AppData\Local\npm-cache\_npx\9b9809298fe40d2c\node_modules\rea-agents\scripts\rea.mjs'
$env:GHIDRA_INSTALL_DIR = 'C:\Users\<user>\AppData\Local\Programs\rea-tools\ghidra_12.2_PUBLIC'
$env:JAVA_HOME = 'C:\Users\<user>\AppData\Local\Programs\rea-tools\jdk-25.0.5+8'
$env:PATH = (Join-Path $env:JAVA_HOME 'bin') + ';' + $env:PATH

foreach ($requiredPath in @($reaNode, $reaEntry,
    (Join-Path $env:JAVA_HOME 'bin\java.exe'),
    (Join-Path $env:GHIDRA_INSTALL_DIR 'support\analyzeHeadless.bat'))) {
    if (-not (Test-Path -LiteralPath $requiredPath -PathType Leaf)) {
        throw "Missing prerequisite: $requiredPath"
    }
}

$rawDoctor = & $reaNode $reaEntry doctor --client codex --provider ghidra --json
$doctorExitCode = $LASTEXITCODE
if (-not $rawDoctor) { throw 'REA doctor returned no JSON.' }
$doctorText = $rawDoctor -join [Environment]::NewLine
$doctor = $doctorText | ConvertFrom-Json
$evidenceDirectory = Join-Path (Split-Path -Parent $PSScriptRoot) 'phase1'
New-Item -ItemType Directory -Path $evidenceDirectory -Force | Out-Null
[System.IO.File]::WriteAllText((Join-Path $evidenceDirectory 'doctor-ghidra.json'),
    $doctorText, [System.Text.UTF8Encoding]::new($false))
$doctor.scope_checks | Select-Object name,ok,classification,detail | Format-Table -AutoSize
Write-Output ('Selected-scope healthy: ' + $doctor.healthy)
Write-Output ('Full diagnostic: ' + (Join-Path $evidenceDirectory 'doctor-ghidra.json'))
exit $doctorExitCode
