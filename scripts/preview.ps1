# Render a private copy of a local .pptx. Never save, quit the host, or close
# a presentation that might already be open. The original stays unchanged.
[CmdletBinding()]
param(
    [Parameter(Mandatory,Position=0)][string]$Path,
    [string]$OutputRoot = [System.IO.Path]::GetTempPath(),
    [ValidateRange(640,4096)][int]$Width = 1280,
    [ValidateSet('Auto','WPS','PowerPoint')][string]$Engine = 'Auto'
)
$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $Path -ErrorAction Stop
if ($source.PSIsContainer -or $source.Extension -ne '.pptx') { throw 'Expected a local .pptx file.' }
$root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputRoot)
$dest = Join-Path $root ('academic-preview-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($dest)
$temp = Join-Path $dest 'readonly.pptx'
$program = if ($Engine -eq 'PowerPoint') { 'PowerPoint.Application' } else { 'KWPP.Application' }
$app = $null
$doc = $null
try {
    Copy-Item -LiteralPath $source.FullName -Destination $temp -ErrorAction Stop
    try { $app = New-Object -ComObject $program -ErrorAction Stop }
    catch {
        if ($Engine -ne 'Auto') {throw}
        $program = 'PowerPoint.Application'
        $app = New-Object -ComObject $program -ErrorAction Stop
    }
    $doc = $app.Presentations.Open($temp, -1, 0, 0)
    $height = [int][Math]::Round($Width * $doc.PageSetup.SlideHeight / $doc.PageSetup.SlideWidth)
    $count = $doc.Slides.Count
    if ($count -lt 1) {throw 'Empty slide deck.'}
    for ($i=1; $i -le $count; $i++) {
        $img = Join-Path $dest ('p{0:D3}.png' -f $i)
        $slide = $doc.Slides.Item($i)
        try { $slide.Export($img,'PNG',$Width,$height) }
        finally { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($slide) }
        if (!(Test-Path -LiteralPath $img -PathType Leaf) -or (Get-Item -LiteralPath $img).Length -lt 32) {
            throw "Rendering failed on slide $i"
        }
    }
    [PSCustomObject]@{Directory=$dest; Slides=$count; Width=$Width; Height=$height; ProgID=$program; ApplicationPath=$app.Path}
}
finally {
    try {
        if ($null -ne $doc) {
            try { $doc.Close() }
            finally { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($doc) }
        }
    }
    finally {
        if ($null -ne $app) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app) }
        if (Test-Path -LiteralPath $temp -PathType Leaf) { Remove-Item -LiteralPath $temp -Force }
    }
}
