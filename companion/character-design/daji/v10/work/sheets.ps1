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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.10',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v10-') -or $images[$i].StartsWith('F-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '左向侧颜' @('V9    68°','V9    82°','V9    90°','V10    68°','V10    82°','V10    90°') @('v9-far','v9-match','v9-other','v10-far','v10-match','v10-other') 458 457 3
New-ComparisonSheet 'profile' '侧面特写' @('V9    修改前','V10    修改后') @('v9-match','v10-match') 567 647 2
New-ComparisonSheet 'stage' '近侧面透视对照' @('V9    修改前','V10    修改后') @('v9-stage','v10-stage') 636 606 2
New-ComparisonSheet 'angles' '正面与右向侧颜' @('V9    正面','V9    45°','V9    90°','V10    正面','V10    45°','V10    90°') @('v9-face','v9-three','v9-side','v10-face','v10-three','v10-side') 461 438 3
New-ComparisonSheet 'sculpt' '灰模轮廓' @('V9    45°','V9    60°','V9    90°','V10    45°','V10    60°','V10    90°') @('v9-clay45','v9-sixty','v9-left','v10-clay45','v10-sixty','v10-left') 449 426 3
New-ComparisonSheet 'lips' '唇形与下巴' @('V9    45°','V10    45°','V9    90°','V10    90°') @('v9-detail45','v10-detail45','v9-detail90','v10-detail90') 549 473 2
New-ComparisonSheet 'pair' '从斜侧面到正侧面' @('V9    45°','V10    45°','V9    90°','V10    90°') @('v9-quarter','v10-quarter','v9-other','v10-other') 523 496 2
New-ComparisonSheet 'turn' '转头时的唇颏轮廓' @('45°','53°','63°','77°','90°') @('v10-detail45','v10-detail53','v10-detail63','v10-detail77','v10-detail90') 327 282 5
New-ComparisonSheet 'vowels' '发音时的唇缘' @('V9    あ','V9    い','V9    う','V9    え','V9    お','V10    あ','V10    い','V10    う','V10    え','V10    お') (@(0..4|ForEach-Object{"v9-test$_"})+@(0..4|ForEach-Object{"v10-test$_"})) 321 255 5
New-ComparisonSheet 'light' '换光与表情' @('V9    60°','V9    换光','V9    闭眼发音','V10    60°','V10    换光','V10    闭眼发音') @('v9-sixty','v9-clay-light','v9-clay-talk','v10-sixty','v10-clay-light','v10-clay-talk') 402 381 3
New-ComparisonSheet 'motion' '环视与眨眼、发音' @('−75°','−63°','−48°','−25°','0°','32°','55°','72°','88°') @(0..8|ForEach-Object{"v10-move$_"}) 365 366 3
New-ComparisonSheet 'expressions' '表情与口型' @('笑眼','惊讶','单眼眨眼 A','单眼眨眼 B','微笑','皱眉','困惑','あ','い','う','え','お') (@(0..6|ForEach-Object{"v10-expr$_"})+@(0..4|ForEach-Object{"v10-vowel$_"})) 370 350 4
New-ComparisonSheet 'head' '侧面与俯仰' @('侧面    65°','俯视    14°','仰视    12°') @('v10-portrait','v10-incline','v10-raised') 438 493 3
New-ComparisonSheet 'pose' '固定机位  ·  头颈骨骼转动' @('左转    54°','左转    32°','正面    眨眼','右转    33°','右转    54°') @(0..4|ForEach-Object{"v10-rig$_"}) 326 352 5

New-ComparisonSheet 'choices' '下巴形状试稿' @('A    偏后','B    偏前','C    偏短','V10    定稿','A    45°','B    45°','C    45°','V10    45°') @('A-color86','B-color86','C-color86','F-color86','A-color45','B-color45','C-color45','F-color45') 346 367 4

New-ComparisonSheet 'extension' '仰头时的下颌与颈部' @('修整前    正面','修整前    斜侧','修整前    侧面','V10    正面','V10    斜侧','V10    侧面') @('E-tilt0','E-tilt1','E-tilt3','F-tilt0','F-tilt1','F-tilt3') 431 389 3
