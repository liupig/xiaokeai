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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.24',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v24-')){$gold}else{$muted}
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
New-ComparisonSheet 'shoulders' '待机时的肩线' @('V23    修改前','V24    修改后') @('v23-idle','v24-idle') 920 384 1
New-ComparisonSheet 'clay' '肩颈轮廓与上臂衔接' @('V23    待机抬肩','V24    待机抬肩','V23    背面','V24    背面','V23    抱胸','V24    抱胸') @('v23-clay-raised','v24-clay-raised','v23-clay-back','v24-clay-back','v23-clay-fold','v24-clay-fold') 662 323 2
New-ComparisonSheet 'angles' '斜侧与抬臂' @('V23    斜侧','V24    斜侧','V23    高举手臂','V24    高举手臂','V23    挥手','V24    挥手') @('v23-clay-three','v24-clay-three','v23-clay-high','v24-clay-high','v23-clay-wave','v24-clay-wave') 490 392 2
New-ComparisonSheet 'poses' '上身动作复核' @('V24    待机','V24    挥手','V24    摊手') @('v24-stage-body','v24-stage-wave','v24-stage-pose') 460 555 3
New-ComparisonSheet 'motion' '肩部动态对照' @('V23    待机抬肩','V24    待机抬肩','V23    鼓掌','V24    鼓掌','V23    比心','V24    比心') @('v23-raised','v24-raised','v23-clap','v24-clap','v23-heart','v24-heart') 668 279 2

New-ComparisonSheet 'peaks' '待机时肩头上抬最明显的两帧' @('V23    第 212 帧','V24    第 212 帧','V23    第 200 帧','V24    第 200 帧') @('v23-clay-peakR','v24-clay-peakR','v23-clay-peakL','v24-clay-peakL') 650 271 2
New-ComparisonSheet 'skin' '肩部皮肤   ·   侧光对比' @('V23    挥手','V24    挥手','V23    高举手臂','V24    高举手臂') @('v23-clay-underarm','v24-clay-underarm','v23-clay-reach','v24-clay-reach') 585 436 2
New-ComparisonSheet 'finish' '皮肤材质与动作' @('V23    高举手臂','V24    高举手臂','V23    鼓掌','V24    鼓掌') @('v23-reach','v24-reach','v23-upper','v24-upper') 550 409 2
New-ComparisonSheet 'body' '腰腹与腿部曲面' @('V23    腰腹','V24    腰腹','V23    膝部','V24    膝部') @('v23-clay-waist','v24-clay-waist','v23-clay-legs','v24-clay-legs') 545 445 2
New-ComparisonSheet 'leg-check' '待机第 39 帧   ·   膝盖与大腿' @('V23    膝部','V24    膝部','V23    大腿','V24    大腿') @('v23-clay-knee-peak','v24-clay-knee-peak','v23-clay-thigh','v24-clay-thigh') 425 450 2
