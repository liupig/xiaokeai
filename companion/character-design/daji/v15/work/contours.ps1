$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Drawing
$rev=Join-Path (Split-Path $PSScriptRoot -Parent) 'review'
$bmp=[Drawing.Bitmap]::new(1590,730)
$g=[Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
function Get-DajiColor([string]$hex){[Drawing.ColorTranslator]::FromHtml($hex)}
function Get-DajiBrush([string]$hex){[Drawing.SolidBrush]::new((Get-DajiColor $hex))}
$ink=Get-DajiBrush '#11151c'
$faint=Get-DajiBrush '#505a6c'
$white=Get-DajiBrush '#fefefe'
$copper=Get-DajiBrush '#965125'
$line=[Drawing.Pen]::new((Get-DajiColor '#f6ad4b'),2.1)
$line.LineJoin=[Drawing.Drawing2D.LineJoin]::Round
$title=[Drawing.Font]::new('Microsoft YaHei UI',25,[Drawing.FontStyle]::Bold)
$label=[Drawing.Font]::new('Microsoft YaHei UI',16,[Drawing.FontStyle]::Bold)
$note=[Drawing.Font]::new('Microsoft YaHei UI',14)
$g.Clear((Get-DajiColor '#edf0f4'))
$g.DrawString('妲己  /  月汐     侧脸剪影',$title,$ink,32,20)
$g.DrawLine($line,1301,49,1353,49)
$g.DrawString('原设轮廓线',$note,$faint,1368,33)
function Get-DajiPoints($tag,[int]$left){
 $pts=[Collections.Generic.List[Drawing.PointF]]::new()
 foreach($t in [IO.File]::ReadLines((Join-Path $PSScriptRoot "temp/line-$tag.csv"))){
  $xy=$t.Split(',')
  $a=[float]::Parse($xy[0],[cultureinfo]::InvariantCulture)
  $b=[float]::Parse($xy[1],[cultureinfo]::InvariantCulture)
  $pts.Add([Drawing.PointF]::new(($left+($a-102)*1.16),(134+($b-296)*1.16)))
 }
 return ,$pts
}
$tags=@('art','v14','v15')
$names=@('原设描线','V14    修改前','V15    修改后')
for($i=0;$i -lt 3;$i++){
 $left=[int](36+512*$i)
 $color=if($i -eq 2){$copper}else{$faint}
 $g.DrawString($names[$i],$label,$color,$left,88)
 $state=$g.Save()
 $panel=[Drawing.Rectangle]::new($left,134,494,518)
 $g.SetClip($panel)
 $g.FillRectangle($white,$panel)
 $pts=Get-DajiPoints $tags[$i] $left
 $pts.Add([Drawing.PointF]::new(($left+501),731))
 $pts.Add([Drawing.PointF]::new(($left+501),134))
 $g.FillPolygon($ink,$pts.ToArray())
 if($i -gt 0){
   $ref=Get-DajiPoints 'art' $left
   $g.DrawLines($line,$ref.ToArray())
 }
 $g.Restore($state)
}
$g.DrawString('两版模型使用同一正交侧视机位。为对齐唇缝和下巴底端，原设轮廓整体上移了 8 像素，未单独缩放五官。',$note,$faint,34,674)
$bmp.Save((Join-Path $rev 'contours.png'),[Drawing.Imaging.ImageFormat]::Png)
foreach($obj in $g,$bmp,$title,$label,$note,$ink,$faint,$white,$copper,$line){$obj.Dispose()}
