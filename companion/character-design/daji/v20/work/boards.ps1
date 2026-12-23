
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.20',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=if($images[$i].StartsWith('ref-')){Join-Path $rev '../../04-head.png'}else{Join-Path $rev ($images[$i]+'.png')}
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v20-')){$gold}else{$muted}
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




New-ComparisonSheet 'front' '刘海与鬓发' @('设定图    正面','V19    修改前','V20    修改后') @('ref-front','v19-front','v20-front') 508 570 3
New-ComparisonSheet 'side' '侧面发束走向' @('设定图    侧面','V19    修改前','V20    修改后') @('ref-side','v19-side','v20-side') 508 570 3
New-ComparisonSheet 'back' '盘发与半扎发结' @('设定图    背面','V19    修改前','V20    修改后') @('ref-back','v19-back','v20-back') 508 570 3
New-ComparisonSheet 'angles' '斜侧与后侧' @('V20    左侧','V20    右侧','V20    斜后') @('v20-left','v20-right','v20-rear') 544 610 3
New-ComparisonSheet 'compare' '银发造型对照' @('V19    修改前','V20    修改后','V19    修改前','V20    修改后') @('v19-front','v20-front','v19-left','v20-left') 610 684 2
New-ComparisonSheet 'detail' '发髻与发根' @('V19    修改前','V20    修改后') @('v19-part','v20-part') 710 609 2
New-ComparisonSheet 'shapes' '灰模轮廓' @('V20    正面','V20    侧面','V20    背面') @('v20-grey-front','v20-grey-side','v20-grey-back') 488 548 3
New-ComparisonSheet 'motion' '转头与表情测试' @('自然','左转','左转与闭眼','右转','右转与微笑','低头与闭眼','抬头','复位') @('v20-pose0','v20-pose1','v20-pose2','v20-pose3','v20-pose4','v20-pose5','v20-pose6','v20-pose7') 380 401 4
