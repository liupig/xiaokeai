$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing
$rev=Join-Path (Split-Path -Parent $PSScriptRoot) 'review'
function New-ComparisonSheet([string]$fileName,[string]$heading,[string[]]$labels,[string[]]$images,[int]$width,[int]$height,[int]$columns){
 $rows=[Math]::Ceiling($images.Count/$columns)
 $canvas=[Drawing.Bitmap]::new([int](54+($width+14)*$columns),[int](118+($height+62)*$rows))
 $g=[Drawing.Graphics]::FromImage($canvas)
 $g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
 $g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
 $g.Clear([Drawing.ColorTranslator]::FromHtml('#111525'))
 $title=[Drawing.Font]::new('Microsoft YaHei UI',23,[Drawing.FontStyle]::Bold)
 $small=[Drawing.Font]::new('Microsoft YaHei UI',14)
 $muted=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#b6c7ec'))
 $gold=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#f5ce9f'))
 $tile=[Drawing.SolidBrush]::new([Drawing.ColorTranslator]::FromHtml('#242b40'))
 $g.DrawString('妲己   /   月汐      '+$heading,$title,[Drawing.Brushes]::White,33,22)
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.23',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v23-')){$gold}else{$muted}
  $g.DrawString($labels[$i],$small,$brush,($x+1),$y)
  $y+=36
  $g.FillRectangle($tile,$x,$y,$width,$height)
  $s=[Math]::Min($width/$src.Width,$height/$src.Height)
  $w=[int]($src.Width*$s);$h=[int]($src.Height*$s)
  $g.DrawImage($src,[Drawing.Rectangle]::new([int]($x+($width-$w)/2),[int]($y+($height-$h)/2),$w,$h))
  $src.Dispose()
 }
 $canvas.Save((Join-Path $rev ($fileName+'.png')),[Drawing.Imaging.ImageFormat]::Png)
 foreach($o in $g,$title,$small,$muted,$gold,$tile,$canvas){$o.Dispose()}
}
New-ComparisonSheet 'shoulders' '待机时的肩线' @('V22    修改前','V23    修改后') @('v22-idle','v23-idle') 920 384 1
New-ComparisonSheet 'clay' '肩颈轮廓与上臂衔接' @('V22    待机抬肩','V23    待机抬肩','V22    背面','V23    背面','V22    抱胸','V23    抱胸') @('v22-clay-raised','v23-clay-raised','v22-clay-back','v23-clay-back','v22-clay-fold','v23-clay-fold') 662 323 2
New-ComparisonSheet 'angles' '斜侧与抬臂' @('V22    斜侧','V23    斜侧','V22    高举手臂','V23    高举手臂','V22    挥手','V23    挥手') @('v22-clay-three','v23-clay-three','v22-clay-high','v23-clay-high','v22-clay-wave','v23-clay-wave') 490 392 2
New-ComparisonSheet 'poses' '上身动作复核' @('V23    待机','V23    挥手','V23    摊手') @('v23-stage-body','v23-stage-wave','v23-stage-pose') 460 555 3
New-ComparisonSheet 'motion' '肩部动态对照' @('V22    待机抬肩','V23    待机抬肩','V22    鼓掌','V23    鼓掌','V22    比心','V23    比心') @('v22-raised','v23-raised','v22-clap','v23-clap','v22-heart','v23-heart') 668 279 2

New-ComparisonSheet 'peaks' '待机时肩头上抬最明显的两帧' @('V22    第 212 帧','V23    第 212 帧','V22    第 200 帧','V23    第 200 帧') @('v22-clay-peakR','v23-clay-peakR','v22-clay-peakL','v23-clay-peakL') 650 271 2
