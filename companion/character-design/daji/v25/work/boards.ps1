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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.25',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v25-')){$gold}else{$muted}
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

New-ComparisonSheet 'detail' '嘴角与下颌   ·   同角度对照' @('V24    斜侧脸','V25    斜侧脸','V24    低头微笑','V25    低头微笑') @('v24-cheek','v25-cheek','v24-nod','v25-nod') 604 451 2
New-ComparisonSheet 'clay' '侧光灰模   ·   唇周和下颌' @('V24    嘴角上方','V25    嘴角上方','V24    耳下至下巴','V25    耳下至下巴') @('v24-clay-lip','v25-clay-lip','v24-clay-jaw','v25-clay-jaw') 600 391 2
New-ComparisonSheet 'model' '对照原设   ·   正脸和侧脸' @('原画    正面','V24    修改前','V25    修改后','原画    侧面','V24    修改前','V25    修改后') @('front-reference','v24-front','v25-front','side-reference','v24-side','v25-side') 495 422 3
New-ComparisonSheet 'jaw' '下颌弧线   ·   隐藏发丝检查' @('V24    侧面','V25    侧面','V24    低头','V25    低头','V24    抬头说话','V25    抬头说话') @('v24-skin-jaw','v25-skin-jaw','v24-skin-nod','v25-skin-nod','v24-skin-lift','v25-skin-lift') 505 378 2
New-ComparisonSheet 'morphs' '唇缘表情检查' @('あ','い','う','え','お','微笑','合唇','生气','为难') @(0..8|ForEach-Object {'v25-emotion'+$_}) 375 297 3
New-ComparisonSheet 'both' '转头和说话' @('斜侧','闭嘴','低头','仰头发音') @('v25-right','v25-close','v25-other','v25-lift') 504 414 2
