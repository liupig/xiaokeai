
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.17',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=if($images[$i].StartsWith('ref-')){Join-Path $rev '../../01-turnaround.png'}else{Join-Path $rev ($images[$i]+'.png')}
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v17-')){$gold}else{$muted}
  $g.DrawString($labels[$i],$small,$brush,($x+1),$y)
  $y+=36
  $g.FillRectangle($tile,$x,$y,$width,$height)
  if($images[$i].StartsWith('ref-')){
   $cx=if($images[$i] -eq 'ref-back'){1237}elseif($images[$i] -eq 'ref-side'){781}else{314}
   $g.DrawImage($src,[Drawing.Rectangle]::new($x,$y,$width,$height),[Drawing.Rectangle]::new(($cx-194),0,388,485),[Drawing.GraphicsUnit]::Pixel)
   $src.Dispose()
   continue
  }
  if($fileName -eq 'detail'){
   $area=if($i -lt 2){[Drawing.Rectangle]::new(160,368,604,478)}else{[Drawing.Rectangle]::new(160,538,604,478)}
   $g.DrawImage($src,[Drawing.Rectangle]::new($x,$y,$width,$height),$area,[Drawing.GraphicsUnit]::Pixel)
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



New-ComparisonSheet 'back' '后发轮廓' @('原设定    背面','V16    修改前','V17    修改后') @('ref-back','v16-hair180','v17-hair180') 508 635 3
New-ComparisonSheet 'front' '肩前与鬓发' @('原设定    正面','V16    修改前','V17    修改后') @('ref-front','v16-hair0','v17-hair0') 508 635 3
New-ComparisonSheet 'side' '侧面层次' @('原设定    侧面','V16    修改前','V17    修改后') @('ref-side','v16-hair90','v17-hair90') 508 635 3
New-ComparisonSheet 'detail' '肩前与发梢细节' @('V16    肩前','V17    肩前','V16    后发','V17    后发') @('v16-hair0','v17-hair0','v16-hair180','v17-hair180') 604 478 2
New-ComparisonSheet 'angles' '银发与海蓝发尾' @('V17    斜前方','V17    侧面','V17    斜后方') @('v17-hair-38','v17-hair90','v17-hair142') 508 635 3
New-ComparisonSheet 'look' '肩下长发' @('V17    正面','V17    背面') @('v17-hair0','v17-hair180') 680 850 2
New-ComparisonSheet 'shapes' '灰模轮廓' @('正面','侧面','背面') @('v17-clay0','v17-clay90','v17-clay180') 480 600 3
New-ComparisonSheet 'motion' '转头与回正' @('自然','转头','转头与发梢摆动','反方向转头','反方向与发梢摆动','抬头','低头','复位') @('v17-pose0','v17-pose1','v17-pose2','v17-pose3','v17-pose4','v17-pose5','v17-pose6','v17-pose7') 354 403 4
