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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.22',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=if($images[$i].StartsWith('ref-')){Join-Path $rev '../../04-head.png'}else{Join-Path $rev ($images[$i]+'.png')}
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v22-')){$gold}else{$muted}
  $g.DrawString($labels[$i],$small,$brush,($x+1),$y)
  $y+=36
  $g.FillRectangle($tile,$x,$y,$width,$height)
  if($images[$i].StartsWith('ref-')){
   $cx=if($images[$i] -eq 'ref-back'){1282}elseif($images[$i] -eq 'ref-side'){790}else{276}
   $g.DrawImage($src,[Drawing.Rectangle]::new($x,$y,$width,$height),[Drawing.Rectangle]::new(($cx-254),0,508,570),[Drawing.GraphicsUnit]::Pixel)
   $src.Dispose()
   continue
  }
  $s=[Math]::Min($width/$src.Width,$height/$src.Height)
  $w=[int]($src.Width*$s);$h=[int]($src.Height*$s)
  $g.DrawImage($src,[Drawing.Rectangle]::new([int]($x+($width-$w)/2),[int]($y+($height-$h)/2),$w,$h))
  $src.Dispose()
 }
 $canvas.Save((Join-Path $rev ($fileName+'.png')),[Drawing.Imaging.ImageFormat]::Png)
 foreach($o in $g,$title,$small,$muted,$gold,$tile,$canvas){$o.Dispose()}
}
New-ComparisonSheet 'hands' '手腕与拇指根部' @('V21    轻弯 18°','V22    轻弯 18°','V21    鼓掌','V22    鼓掌') @('v21-lightwrist','v22-lightwrist','v21-claphand','v22-claphand') 498 490 2
New-ComparisonSheet 'arm' '转腕与屈肘' @('V21    摊手','V22    摊手','V21    挥手时的肘部','V22    挥手时的肘部') @('v21-turnwrist','v22-turnwrist','v21-waveelbow','v22-waveelbow') 460 452 2
New-ComparisonSheet 'movement' '双手动作复核' @('V21    待机','V22    待机','V21    挥手','V22    挥手','V21    左手鼓掌','V22    左手鼓掌','V21    轻弯','V22    轻弯') @('v21-idle','v22-idle','v21-wave','v22-wave','v21-left','v22-left','v21-light','v22-light') 350 344 4
New-ComparisonSheet 'feet' '脚踝复核' @('V21    脚踝 18°','V22    脚踝 18°','V21    挥手站姿','V22    挥手站姿') @('v21-ankle','v22-ankle','v21-shoe','v22-shoe') 415 408 2
New-ComparisonSheet 'overall' '同一动作下的手臂位置' @('V21    摊手','V22    摊手','V21    抱胸思考','V22    抱胸思考') @('v21-overall-pose','v22-overall-pose','v21-overall-cross','v22-overall-cross') 530 512 2
