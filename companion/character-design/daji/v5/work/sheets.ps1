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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.05',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v5-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '正脸对照' @('设定图    正面','V4    修改前','V5    修改后') @('front-reference','v4-face','v5-face') 530 452 3
New-ComparisonSheet 'details' '眉眼与鼻唇' @('V4    眉眼','V5    眉眼','V4    鼻唇','V5    鼻唇') @('v4-eye','v5-eye','v4-mouth','v5-mouth') 542 441 2
New-ComparisonSheet 'expressions' '正面表情测试' @('自然','微笑','闭眼与发音','眨眼 A','眨眼 B','笑眼','皱眉','困惑','惊讶') @('v5-face','v5-smile','v5-speech','v5-expression0','v5-expression1','v5-expression2','v5-expression3','v5-expression4','v5-expression5') 412 340 3
New-ComparisonSheet 'phonemes' '正面口型测试' @('自然','あ','い','う','え','お') @('v5-mouth','v5-vowel0','v5-vowel1','v5-vowel2','v5-vowel3','v5-vowel4') 420 278 3
New-ComparisonSheet 'sculpt' '正面灰模与成妆' @('灰模    静态','V5    静态','灰模    闭眼与发音','V5    闭眼与发音') @('clay-face','v5-face','clay-speech','v5-speech') 561 479 2
