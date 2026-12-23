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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.08',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v8-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '左向侧颜' @('V7    68°','V7    82°','V7    90°','V8    68°','V8    82°','V8    90°') @('v7-far','v7-match','v7-other','v8-far','v8-match','v8-other') 458 457 3
New-ComparisonSheet 'profile' '侧面特写' @('V7    修改前','V8    修改后') @('v7-match','v8-match') 567 647 2
New-ComparisonSheet 'stage' '近侧面透视对照' @('V7    修改前','V8    修改后') @('v7-stage','v8-stage') 636 606 2
New-ComparisonSheet 'angles' '正面与右向侧颜' @('V7    正面','V7    45°','V7    90°','V8    正面','V8    45°','V8    90°') @('v7-face','v7-three','v7-side','v8-face','v8-three','v8-side') 461 438 3
New-ComparisonSheet 'sculpt' '原脸与灰模' @('V37    原脸    80°','V7    80°','V8    80°','V37    原脸    90°','V7    90°','V8    90°') @('v37-eighty','v7-eighty','v8-eighty','v37-left','v7-left','v8-left') 449 426 3
New-ComparisonSheet 'light' '换光与表情' @('V7    60°','V7    换光','V7    闭眼发音','V8    60°','V8    换光','V8    闭眼发音') @('v7-sixty','v7-clay-light','v7-clay-talk','v8-sixty','v8-clay-light','v8-clay-talk') 402 381 3
New-ComparisonSheet 'motion' '环视与眨眼、发音' @('−75°','−63°','−48°','−25°','0°','32°','55°','72°','88°') @(0..8|ForEach-Object{"v8-move$_"}) 365 366 3
New-ComparisonSheet 'expressions' '表情与口型' @('笑眼','惊讶','单眼眨眼 A','单眼眨眼 B','微笑','皱眉','困惑','あ','い','う','え','お') (@(0..6|ForEach-Object{"v8-expr$_"})+@(0..4|ForEach-Object{"v8-vowel$_"})) 370 350 4
New-ComparisonSheet 'head' '侧面与俯仰' @('侧面    65°','俯视    14°','仰视    12°') @('v8-portrait','v8-incline','v8-raised') 438 493 3
New-ComparisonSheet 'pose' '固定机位  ·  头颈骨骼转动' @('左转    54°','左转    32°','正面    眨眼','右转    33°','右转    54°') @(0..4|ForEach-Object{"v8-rig$_"}) 326 352 5
