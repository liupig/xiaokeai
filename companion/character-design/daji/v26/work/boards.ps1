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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.26',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v26-')){$gold}else{$muted}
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

New-ComparisonSheet 'raise' '高举挥手   ·   同一动作第 28 帧' @('V25    修改前','V26    修改后') @('v25-raise','v26-raise') 551 699 2
New-ComparisonSheet 'arm' '手臂轮廓   ·   同一动作下的灰模' @('V25    正看','V26    正看','V25    斜看','V26    斜看') @('v25-clay-raise','v26-clay-raise','v25-clay-extension','v26-clay-extension') 282 656 4
New-ComparisonSheet 'shoulder' '肩根和腋下   ·   斜侧与抬臂' @('V25    举手','V26    举手','V25    转肩','V26    转肩') @('v25-clay-joint','v26-clay-joint','v25-clay-turn','v26-clay-turn') 483 473 2
New-ComparisonSheet 'elbow' '弯肘与伸展' @('V25    屈肘','V26    屈肘','V25    向外伸展','V26    向外伸展') @('v25-clay-wave','v26-clay-wave','v25-clay-high','v26-clay-high') 532 474 2
New-ComparisonSheet 'motion' '动态检查   ·   双臂和腕饰' @('斜侧举手','落臂','屈肘挥手','向外伸展','抱臂','合掌') @('v26-turn','v26-reach','v26-wave','v26-hello','v26-cross','v26-clap') 437 487 3
New-ComparisonSheet 'relax' '自然站姿与侧面肘线' @('V25    肩至手腕','V26    肩至手腕','V25    侧面','V26    侧面') @('v25-clay-relax','v26-clay-relax','v25-clay-elbow','v26-clay-elbow') 301 578 4
New-ComparisonSheet 'idle' '自然待机   ·   同镜头' @('V25    修改前','V26    修改后') @('v25-idle','v26-idle') 535 635 2
