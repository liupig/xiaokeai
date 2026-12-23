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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.07',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v7-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '侧脸轮廓对照' @('V6    45°','V6    68°','V6    90°','V7    45°','V7    68°','V7    90°') @('v6-three','v6-turn','v6-side','v7-three','v7-turn','v7-side') 478 454 3
New-ComparisonSheet 'angles' '正面与另一侧' @('V6    正面','V6    45°','V6    68°','V7    正面','V7    45°','V7    68°') @('v6-face','v6-quarter','v6-far','v7-face','v7-quarter','v7-far') 468 444 3
New-ComparisonSheet 'sculpt' '灰模轮廓对照' @('V6    45°','V6    68°','V6    90°','V7    45°','V7    68°','V7    90°') @('v6-clay45','v6-clay68','v6-clay90','v7-clay45','v7-clay68','v7-clay90') 402 381 3
New-ComparisonSheet 'light' '换光与表情' @('V6    右侧','V6    换光','V6    闭眼发音','V7    右侧','V7    换光','V7    闭眼发音') @('v6-clayR','v6-clay-light','v6-clay-talk','v7-clayR','v7-clay-light','v7-clay-talk') 402 381 3
New-ComparisonSheet 'motion' '环视与眨眼、发音' @('−75°','−63°','−48°','−25°','0°','32°','55°','72°','88°') @(0..8|ForEach-Object{"v7-move$_"}) 365 366 3
New-ComparisonSheet 'expressions' '表情与口型' @('笑眼','惊讶','单眼眨眼 A','单眼眨眼 B','微笑','皱眉','困惑','あ','い','う','え','お') (@(0..6|ForEach-Object{"v7-expr$_"})+@(0..4|ForEach-Object{"v7-vowel$_"})) 370 350 4
New-ComparisonSheet 'head' '侧面与俯仰' @('侧面    65°','俯视    14°','仰视    12°') @('v7-portrait','v7-incline','v7-raised') 438 493 3
New-ComparisonSheet 'pose' '固定机位  ·  头颈骨骼转动' @('左转    54°','左转    32°','正面    眨眼','右转    33°','右转    54°') @(0..4|ForEach-Object{"v7-rig$_"}) 326 352 5
