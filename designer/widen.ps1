$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationCore
$pen = [Windows.Media.Pen]::new([Windows.Media.Brushes]::Black,16.0)
$pen.StartLineCap=$pen.EndLineCap=$pen.LineJoin='Round'
$pen.Freeze()
$tol = [Windows.Media.ToleranceType]::Absolute
$paths=ConvertFrom-Json -InputObject ([IO.File]::ReadAllText("$PSScriptRoot\paths.json"))
$out=[IO.StreamWriter]::new("$PSScriptRoot\outlines.txt",$false)
try {
  foreach ($path in $paths) {
    $stroke=[Windows.Media.Geometry]::Parse($path)
    $outline=$stroke.GetWidenedPathGeometry($pen,0.09,$tol).GetOutlinedPathGeometry(0.06,$tol).GetFlattenedPathGeometry(0.1,$tol)
    $out.WriteLine($outline.ToString([CultureInfo]::InvariantCulture))
  }
} finally { $out.Dispose() }
