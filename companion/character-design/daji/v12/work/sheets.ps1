param([switch]$ReferenceOnly)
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.12',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v12-')){$gold}else{$muted}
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

New-ComparisonSheet 'reference' '正脸和侧脸  ·  设定与实模' @('原设定    正面','V11    正面','V12    正面','原设定    侧面','V11    90°','V12    90°') @('front-reference','v11-fixed0','v12-fixed0','side-reference','v11-fixedside','v12-fixedside') 536 457 3
New-ComparisonSheet 'reference-45' '转面  ·  同机位对照' @('V11    45°','V11    75°','V11    90°','V12    45°','V12    75°','V12    90°') @('v11-fixed45','v11-fixed75','v11-fixedside','v12-fixed45','v12-fixed75','v12-fixedside') 507 433 3
New-ComparisonSheet 'gaze' '视线、眨眼和俯仰' @('左看','闭眼过渡','闭眼','右看','向上看','侧面闭眼过渡','侧面闭眼','向下看','低头 A','低头 B','仰头 A','仰头 B') @(0..11|ForEach-Object{"v12-gaze$_"}) 344 325 4
New-ComparisonSheet 'sides' '侧面眼位与下颌线' @('原设定','V11','V12') @('side-reference','v11-fixedside','v12-fixedside') 515 439 3
New-ComparisonSheet 'close' '实模  ·  正面和两个斜侧面' @('V12   右向 48°','V12   正面','V12   左向 48°') @('v12-portrait3r','v12-fixed0','v12-portrait3q') 460 563 3
if($ReferenceOnly){return}
New-ComparisonSheet 'comparison' '左向侧颜' @('V11    68°','V11    82°','V11    90°','V12    68°','V12    82°','V12    90°') @('v11-far','v11-match','v11-other','v12-far','v12-match','v12-other') 458 457 3
New-ComparisonSheet 'profile' '侧面特写' @('V11    修改前','V12    修改后') @('v11-match','v12-match') 567 647 2
New-ComparisonSheet 'stage' '近侧面透视对照' @('V11    修改前','V12    修改后') @('v11-stage','v12-stage') 636 606 2
New-ComparisonSheet 'angles' '正面与右向侧颜' @('V11    正面','V11    45°','V11    90°','V12    正面','V12    45°','V12    90°') @('v11-face','v11-three','v11-side','v12-face','v12-three','v12-side') 461 438 3
New-ComparisonSheet 'sculpt' '灰模轮廓' @('V11    45°','V11    60°','V11    90°','V12    45°','V12    60°','V12    90°') @('v11-clay45','v11-sixty','v11-left','v12-clay45','v12-sixty','v12-left') 449 426 3
New-ComparisonSheet 'lips' '唇形与下巴' @('V11    45°','V12    45°','V11    90°','V12    90°') @('v11-detail45','v12-detail45','v11-detail90','v12-detail90') 549 473 2
New-ComparisonSheet 'pair' '从斜侧面到正侧面' @('V11    45°','V12    45°','V11    90°','V12    90°') @('v11-quarter','v12-quarter','v11-other','v12-other') 523 496 2
New-ComparisonSheet 'turn' '转头时的唇颏轮廓' @('45°','53°','63°','77°','90°') @('v12-detail45','v12-detail53','v12-detail63','v12-detail77','v12-detail90') 327 282 5
New-ComparisonSheet 'vowels' '发音时的唇缘' @('V11    あ','V11    い','V11    う','V11    え','V11    お','V12    あ','V12    い','V12    う','V12    え','V12    お') (@(0..4|ForEach-Object{"v11-test$_"})+@(0..4|ForEach-Object{"v12-test$_"})) 321 255 5
New-ComparisonSheet 'light' '换光与表情' @('V11    60°','V11    换光','V11    闭眼发音','V12    60°','V12    换光','V12    闭眼发音') @('v11-sixty','v11-clay-light','v11-clay-talk','v12-sixty','v12-clay-light','v12-clay-talk') 402 381 3
New-ComparisonSheet 'motion' '环视与眨眼、发音' @('−75°','−63°','−48°','−25°','0°','32°','55°','72°','88°') @(0..8|ForEach-Object{"v12-move$_"}) 365 366 3
New-ComparisonSheet 'expressions' '表情与口型' @('笑眼','惊讶','单眼眨眼 A','单眼眨眼 B','微笑','皱眉','困惑','あ','い','う','え','お') (@(0..6|ForEach-Object{"v12-expr$_"})+@(0..4|ForEach-Object{"v12-vowel$_"})) 370 350 4
New-ComparisonSheet 'head' '侧面与俯仰' @('侧面    65°','俯视    14°','仰视    12°') @('v12-portrait','v12-incline','v12-raised') 438 493 3
New-ComparisonSheet 'pose' '固定机位  ·  头颈骨骼转动' @('左转    54°','左转    32°','正面    眨眼','右转    33°','右转    54°') @(0..4|ForEach-Object{"v12-rig$_"}) 326 352 5


New-ComparisonSheet 'extension' '仰头时的下颌与颈部' @('V11    正面','V11    斜侧','V11    侧面','V12    正面','V12    斜侧','V12    侧面') @('v11-tilt0','v11-tilt1','v11-tilt3','v12-tilt0','v12-tilt1','v12-tilt3') 431 389 3
