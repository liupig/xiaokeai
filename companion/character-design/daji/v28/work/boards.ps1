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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.28',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=Join-Path $rev ($images[$i]+'.png')
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v28-')){$gold}else{$muted}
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

New-ComparisonSheet 'portrait' '耳廓与狐耳   ·   同机位对照' @('V27    原有耳廓与耳坠','V28    耳轮、耳窝与耳垂','V27    原有狐耳','V28    耳尖与内绒') @('v27-gem','v28-gem','v27-peak','v28-peak') 474 534 2
New-ComparisonSheet 'front' '正面   ·   双耳与耳饰' @('V27    修改前','V28    修改后') @('v27-front','v28-front') 540 600 2
New-ComparisonSheet 'clay' '耳廓结构   ·   隐藏鬓发与耳坠' @('V27    斜侧','V28    斜侧','V27    另一侧','V28    另一侧') @('v27-pinna','v28-pinna','v27-pinna2','v28-pinna2') 461 445 2
New-ComparisonSheet 'views' '耳饰与鬓发   ·   保留完整造型' @('V28    正侧','V28    反侧','V28    狐耳侧面','V28    狐耳背面') @('v28-side','v28-other','v28-profile','v28-rear') 472 453 2
New-ComparisonSheet 'movement' '快速转头和俯仰   ·   开启物理' @('静止','转头','急停','反向转头','反向急停','回正','回正后','静止复位') @('v28-pose0','v28-pose1','v28-pose2','v28-pose3','v28-pose4','v28-pose5','v28-pose6','v28-pose7') 298 331 4
