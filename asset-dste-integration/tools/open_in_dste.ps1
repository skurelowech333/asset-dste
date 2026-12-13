param(
    [Parameter(Position = 0)]
    [string] $Trajectory
)

$ErrorActionPreference = 'Stop'
if (-not $Trajectory) {
    $Trajectory = Join-Path $PSScriptRoot 'asset_lunar_orbit.dste.txt'
}
$Trajectory = (Resolve-Path -LiteralPath $Trajectory).Path

$dsteJar = Get-ChildItem (Join-Path $PSScriptRoot '..') -Recurse -Filter 'DSTE-1.0.0.0-jar-with-dependencies.jar' -ErrorAction SilentlyContinue |
    Select-Object -First 1 -ExpandProperty FullName
if (-not $dsteJar) {
    throw 'Could not find DSTE-1.0.0.0-jar-with-dependencies.jar under the workspace.'
}

$java = (Get-Command java.exe -ErrorAction Stop).Source
$javac = (Get-Command javac.exe -ErrorAction Stop).Source
$launcherSource = Join-Path $PSScriptRoot 'DsteTrajectoryLauncher.java'
$buildDir = Join-Path $env:TEMP 'dste-asset-launcher'
New-Item -ItemType Directory -Path $buildDir -Force | Out-Null
& $javac -cp $dsteJar -d $buildDir $launcherSource
if ($LASTEXITCODE -ne 0) { throw 'Could not compile the DSTE trajectory launcher.' }
$classPath = "$buildDir;$dsteJar"
& $java -cp $classPath DsteTrajectoryLauncher $Trajectory
exit $LASTEXITCODE
