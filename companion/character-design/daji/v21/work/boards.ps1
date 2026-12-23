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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.21',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=if($images[$i].StartsWith('ref-')){Join-Path $rev '../../04-head.png'}else{Join-Path $rev ($images[$i]+'.png')}
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v21-')){$gold}else{$muted}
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
New-ComparisonSheet 'front' '狐耳正面' @('V20    修改前','V21    修改后') @('v20-front','v21-front') 640 710 2
New-ComparisonSheet 'detail' '耳廓与耳心绒毛' @('V20    修改前','V21    修改后') @('v20-ear','v21-ear') 610 733 2
New-ComparisonSheet 'angles' '斜侧与正侧' @('V20    斜侧','V21    斜侧','V20    正侧','V21    正侧') @('v20-turn','v21-turn','v20-side','v21-side') 550 611 2
New-ComparisonSheet 'solo' '狐耳独立造型' @('V21    正面','V21    耳窝','V21    耳背') @('v21-solo0','v21-solo49','v21-solo128') 460 613 3
New-ComparisonSheet 'shapes' '灰模轮廓' @('V21    正面','V21    斜侧','V21    后侧') @('v21-clay-front','v21-clay-turn','v21-clay-back') 460 510 3
New-ComparisonSheet 'motion' '转头与回弹' @('静止','转头','急停与闭眼','反向转头','反向急停','回正','回正后','静止复位') @('v21-pose0','v21-pose1','v21-pose2','v21-pose3','v21-pose4','v21-pose5','v21-pose6','v21-pose7') 370 411 4
