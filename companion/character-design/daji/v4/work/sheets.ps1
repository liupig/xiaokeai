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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.04',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v4-')){$gold}else{$muted}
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
New-ComparisonSheet 'hands' '手指与手腕' @('V3    待机 · 右手','V4    待机 · 右手','V3    挥手 · 右手','V4    挥手 · 右手','V3    待机 · 左手','V4    待机 · 左手','V3    挥手 · 左手','V4    挥手 · 左手') @('v3-idle-R','v4-idle-R','v3-wave-R','v4-wave-R','v3-idle-L','v4-idle-L','v3-wave-L','v4-wave-L') 332 385 4
New-ComparisonSheet 'hair' '发型对照' @('V3    正面','V4    正面','V3    发髻与后脑','V4    发髻与后脑','V3    侧面','V4    侧面','V3    后发','V4    后发') @('v3-face','v4-face','v3-gather','v4-gather','v3-profile','v4-profile','v3-flow','v4-flow') 432 572 4
New-ComparisonSheet 'lips' '唇形与发音' @('V3    自然闭口','V4    自然闭口','V4    微笑发音','V4    あ','V4    い','V4    う','V4    え','V4    お','V4    侧面轮廓') @('v3-mouth','v4-mouth','v4-talk','v4-vowel0','v4-vowel1','v4-vowel2','v4-vowel3','v4-vowel4','v4-profile') 435 325 3
New-ComparisonSheet 'comparison' '局部返修' @('V3    待机','V4    待机','V3    挥手','V4    挥手','V3    正面','V4    正面','V3    发髻','V4    发髻','V3    闭口','V4    闭口','V3    说话','V4    说话') @('v3-idle-R','v4-idle-R','v3-wave-R','v4-wave-R','v3-face','v4-face','v3-gather','v4-gather','v3-mouth','v4-mouth','v3-talk','v4-talk') 298 313 4
