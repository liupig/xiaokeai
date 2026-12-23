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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.06',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v6-')){$gold}else{$muted}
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
New-ComparisonSheet 'comparison' '正脸对照' @('设定图    正面','V5    修改前','V6    修改后') @('front-reference','v5-face','v6-face') 530 452 3
New-ComparisonSheet 'expressions' '正面表情测试' @('自然','微笑','闭眼与发音','眨眼 A','眨眼 B','笑眼','皱眉','困惑','惊讶') @('v6-face','v6-smile','v6-speech','v6-expression0','v6-expression1','v6-expression2','v6-expression3','v6-expression4','v6-expression5') 412 340 3
New-ComparisonSheet 'phonemes' '正面口型测试' @('自然','あ','い','う','え','お') @('v6-mouth','v6-vowel0','v6-vowel1','v6-vowel2','v6-vowel3','v6-vowel4') 420 278 3
New-ComparisonSheet 'sculpt' '正面灰模与成妆' @('灰模    静态','V6    静态','灰模    闭眼与发音','V6    闭眼与发音') @('clay-face','v6-face','clay-speech','v6-speech') 561 479 2

# Registered front crops. All nine panels use matching rectangles in the original camera.
foreach ($f in 'front-reference','v5-face','v6-face'){
 $im=[Drawing.Bitmap]::FromFile((Join-Path $rev ($f+'.png')))
 $regionList=@(@('left',107,163,288,145),@('right',510,160,288,145),@('lips',316,457,288,145))
 foreach ($item in $regionList){
  $rect=[Drawing.Rectangle]::new($item[1],$item[2],$item[3],$item[4])
  $piece=$im.Clone($rect,[Drawing.Imaging.PixelFormat]::Format32bppArgb)
  $piece.Save((Join-Path $rev ($f+'-'+$item[0]+'.png')),[Drawing.Imaging.ImageFormat]::Png)
  $piece.Dispose()
 }
 $im.Dispose()
}
New-ComparisonSheet 'details' '眼睛、睫毛与唇形' @('设定图    画面左眼','V5    修改前','V6    修改后','设定图    画面右眼','V5    修改前','V6    修改后','设定图    嘴唇','V5    修改前','V6    修改后') @('front-reference-left','v5-face-left','v6-face-left','front-reference-right','v5-face-right','v6-face-right','front-reference-lips','v5-face-lips','v6-face-lips') 470 237 3
New-ComparisonSheet 'motion' '眨眼与发音的连续变化' @('睁眼','闭合 35%','闭合 71%','闭眼','睁开中','接近复位') @('v6-motion0','v6-motion1','v6-motion2','v6-motion3','v6-motion4','v6-motion5') 404 345 3
