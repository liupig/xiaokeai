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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.09',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v9-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '左向侧颜' @('V8    68°','V8    82°','V8    90°','V9    68°','V9    82°','V9    90°') @('v8-far','v8-match','v8-other','v9-far','v9-match','v9-other') 458 457 3
New-ComparisonSheet 'profile' '侧面特写' @('V8    修改前','V9    修改后') @('v8-match','v9-match') 567 647 2
New-ComparisonSheet 'stage' '近侧面透视对照' @('V8    修改前','V9    修改后') @('v8-stage','v9-stage') 636 606 2
New-ComparisonSheet 'angles' '正面与右向侧颜' @('V8    正面','V8    45°','V8    90°','V9    正面','V9    45°','V9    90°') @('v8-face','v8-three','v8-side','v9-face','v9-three','v9-side') 461 438 3
New-ComparisonSheet 'sculpt' '灰模轮廓' @('V8    45°','V8    60°','V8    90°','V9    45°','V9    60°','V9    90°') @('v8-clay45','v8-sixty','v8-left','v9-clay45','v9-sixty','v9-left') 449 426 3
New-ComparisonSheet 'lips' '唇形与下巴' @('V8    45°','V9    45°','V8    90°','V9    90°') @('v8-detail45','v9-detail45','v8-detail90','v9-detail90') 549 473 2
New-ComparisonSheet 'pair' '从斜侧面到正侧面' @('V8    45°','V9    45°','V8    90°','V9    90°') @('v8-quarter','v9-quarter','v8-other','v9-other') 523 496 2
New-ComparisonSheet 'turn' '转头时的唇颏轮廓' @('45°','53°','63°','77°','90°') @('v9-detail45','v9-detail53','v9-detail63','v9-detail77','v9-detail90') 327 282 5
New-ComparisonSheet 'vowels' '发音时的唇缘' @('V8    あ','V8    い','V8    う','V8    え','V8    お','V9    あ','V9    い','V9    う','V9    え','V9    お') (@(0..4|ForEach-Object{"v8-test$_"})+@(0..4|ForEach-Object{"v9-test$_"})) 321 255 5
New-ComparisonSheet 'light' '换光与表情' @('V8    60°','V8    换光','V8    闭眼发音','V9    60°','V9    换光','V9    闭眼发音') @('v8-sixty','v8-clay-light','v8-clay-talk','v9-sixty','v9-clay-light','v9-clay-talk') 402 381 3
New-ComparisonSheet 'motion' '环视与眨眼、发音' @('−75°','−63°','−48°','−25°','0°','32°','55°','72°','88°') @(0..8|ForEach-Object{"v9-move$_"}) 365 366 3
New-ComparisonSheet 'expressions' '表情与口型' @('笑眼','惊讶','单眼眨眼 A','单眼眨眼 B','微笑','皱眉','困惑','あ','い','う','え','お') (@(0..6|ForEach-Object{"v9-expr$_"})+@(0..4|ForEach-Object{"v9-vowel$_"})) 370 350 4
New-ComparisonSheet 'head' '侧面与俯仰' @('侧面    65°','俯视    14°','仰视    12°') @('v9-portrait','v9-incline','v9-raised') 438 493 3
New-ComparisonSheet 'pose' '固定机位  ·  头颈骨骼转动' @('左转    54°','左转    32°','正面    眨眼','右转    33°','右转    54°') @(0..4|ForEach-Object{"v9-rig$_"}) 326 352 5
