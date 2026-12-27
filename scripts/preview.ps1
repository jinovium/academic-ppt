# Render a private copy of a local .pptx. Never save, quit the host, or close
# a presentation that might already be open. The original stays unchanged.
[CmdletBinding()]
param(
    [Parameter(Mandatory,Position=0)][string]$Path,
    [string]$OutputRoot = [System.IO.Path]::GetTempPath(),
    [ValidateRange(640,4096)][int]$Width = 1280,
    [ValidateSet('Auto','WPS','PowerPoint')][string]$Engine = 'Auto',
    [switch]$CheckText
)
$ErrorActionPreference = 'Stop'
$source = Get-Item -LiteralPath $Path -ErrorAction Stop
if ($source.PSIsContainer -or $source.Extension -ne '.pptx') { throw 'Expected a local .pptx file.' }
$root = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputRoot)
$dest = Join-Path $root ('academic-preview-' + [guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($dest)
$temp = Join-Path $dest 'readonly.pptx'
# ProgID can be registered to WPS even with Microsoft Office installed.
# Prefer a running Microsoft application. Do not change COM registration.
function Get-RunningPowerPoint {
    if (-not ('AcademicPpt.RunningOffice' -as [type])) {
        Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
namespace AcademicPpt {
    public static class RunningOffice {
        [DllImport("oleaut32.dll", PreserveSig=false)]
        public static extern void GetActiveObject(ref Guid clsid, IntPtr reserved,
            [MarshalAs(UnmanagedType.IUnknown)] out object application);
    }
}
"@
    }
    $id = [Guid]'91493441-5A91-11CF-8700-00AA0060263B'
    $instance = $null
    try { [AcademicPpt.RunningOffice]::GetActiveObject([ref]$id, [IntPtr]::Zero, [ref]$instance) }
    catch { return $null }
    return $instance
}

# Inspect the actual Office layout after export. Shapes on the school's two
# bookends are checked separately against the template, never resized here.
function Test-TextBounds($shape, $index) {
    if ($shape.HasTable -eq -1) {
        $table = $shape.Table
        for ($r=1; $r -le $table.Rows.Count; $r++) {
            for ($c=1; $c -le $table.Columns.Count; $c++) {
                Test-TextBounds $table.Cell($r,$c).Shape "$index cell $r,$c"
            }
        }
        return
    }
    if ($shape.HasTextFrame -ne -1 -or $shape.TextFrame2.HasText -ne -1) { return }
    $range = $shape.TextFrame2.TextRange
    $script:checkedCount++
    # Allow for fractional point rounding and font overshoot.
    $dw = [Math]::Round($range.BoundWidth - $shape.Width,2)
    $dh = [Math]::Round($range.BoundHeight - $shape.Height,2)
    if ($dw -gt 1.5 -or $dh -gt 1.5) {
        $script:violations += "slide $index $($shape.Name) / width $dw height $dh pt"
    }
}
$checkedCount = 0
$violations = @()
if ($CheckText -and $Engine -ne 'PowerPoint') { throw 'Text measurement requires -Engine PowerPoint.' }
$program = if ($Engine -eq 'WPS') { 'KWPP.Application' } else { 'PowerPoint.Application' }
$app = $null
$doc = $null
try {
    Copy-Item -LiteralPath $source.FullName -Destination $temp -ErrorAction Stop
    if ($Engine -ne 'WPS') {
        try {
            $app = Get-RunningPowerPoint
            if ($null -eq $app) { $app = New-Object -ComObject $program -ErrorAction Stop }
            if ($app.Name -ne 'Microsoft PowerPoint' -or
                !(Test-Path -LiteralPath (Join-Path $app.Path 'POWERPNT.EXE') -PathType Leaf)) {
                throw "PowerPoint.Application resolved to $($app.Path). Open Microsoft PowerPoint and retry."
            }
        } catch {
            if ($Engine -eq 'PowerPoint') { throw }
            if ($null -ne $app) { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app) }
            $app = $null
            $program = 'KWPP.Application'
        }
    }
    if ($null -eq $app) { $app = New-Object -ComObject $program -ErrorAction Stop }
    $doc = $app.Presentations.Open($temp, -1, 0, 0)
    $height = [int][Math]::Round($Width * $doc.PageSetup.SlideHeight / $doc.PageSetup.SlideWidth)
    $count = $doc.Slides.Count
    if ($count -lt 1) {throw 'Empty slide deck.'}
    for ($i=1; $i -le $count; $i++) {
        $img = Join-Path $dest ('p{0:D3}.png' -f $i)
        $slide = $doc.Slides.Item($i)
        try {
            $slide.Export($img,'PNG',$Width,$height)
            if ($CheckText -and $i -gt 1 -and $i -lt $count) {
                foreach ($shape in $slide.Shapes) { Test-TextBounds $shape $i }
            }
        }
        finally { [void][Runtime.InteropServices.Marshal]::ReleaseComObject($slide) }
        if (!(Test-Path -LiteralPath $img -PathType Leaf) -or (Get-Item -LiteralPath $img).Length -lt 32) {
            throw "Rendering failed on slide $i"
        }
    }
    if ($violations.Count) {
        throw "Text overflow in $dest. Reflow the source and render again. $($violations -join ' / ')"
    }
    [PSCustomObject]@{Directory=$dest; TextBoxesChecked=$checkedCount; Slides=$count; Width=$Width; Height=$height; ProgID=$program; ApplicationPath=$app.Path; ApplicationName=$app.Name; Version=$app.Version}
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
