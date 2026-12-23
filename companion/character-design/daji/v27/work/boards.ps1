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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.27',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v27-')){$gold}else{$muted}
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

New-ComparisonSheet 'roots' '耳根贴合   ·   隐藏头发和饰物' @('V26    耳廓与侧脸','V27    耳廓与侧脸','V26    狐耳后缘','V27    狐耳后缘') @('v26-pinna','v27-pinna','v26-root','v27-root') 520 444 2
New-ComparisonSheet 'profile' '狐耳外沿   ·   侧面与斜下方' @('V26    侧面','V27    侧面','V26    斜下方','V27    斜下方') @('v26-profile','v27-profile','v26-frontlow','v27-frontlow') 542 461 2
New-ComparisonSheet 'front' '双耳正面   ·   相同机位与光照' @('V26    修改前','V27    修改后') @('v26-front','v27-front') 526 584 2
New-ComparisonSheet 'both' '两侧耳根   ·   灰模正面' @('V26    修改前','V27    修改后') @('v26-base','v27-base') 548 460 2
New-ComparisonSheet 'details' '耳垂和耳后   ·   隐藏头发和饰物' @('V26    耳廓','V27    耳廓','V26    耳后','V27    耳后') @('v26-lower','v27-lower','v26-bridge','v27-bridge') 510 395 2
New-ComparisonSheet 'movement' '快速转头和俯仰   ·   开启物理' @('静止','转头','急停','反向转头','反向急停','回正','回正后','静止复位') @('v27-pose0','v27-pose1','v27-pose2','v27-pose3','v27-pose4','v27-pose5','v27-pose6','v27-pose7') 298 331 4
