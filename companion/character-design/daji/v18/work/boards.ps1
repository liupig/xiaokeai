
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.18',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $source=if($images[$i] -eq 'ref-suit'){Join-Path $rev '../../02-costume.png'}else{Join-Path $rev ($images[$i]+'.png')}
  $src=[Drawing.Image]::FromFile($source)
  $brush=if($images[$i].StartsWith('v18-')){$gold}else{$muted}
  $g.DrawString($labels[$i],$small,$brush,($x+1),$y)
  $y+=36
  $g.FillRectangle($tile,$x,$y,$width,$height)
  if($images[$i] -eq 'ref-suit'){
   $area=[Drawing.Rectangle]::new(27,5,337,867)
   $w=[int]($height*337/867)
   $g.DrawImage($src,[Drawing.Rectangle]::new([int]($x+($width-$w)/2),$y,$w,$height),$area,[Drawing.GraphicsUnit]::Pixel)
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




New-ComparisonSheet 'swim' '泳装与腰饰' @('V17    修改前','V18    修改后') @('v17-swim','v18-swim') 632 695 2
New-ComparisonSheet 'look' '全身轮廓' @('泳装设定','V17    修改前','V18    修改后') @('ref-suit','v17-body','v18-body') 508 892 3
New-ComparisonSheet 'train' '腰纱与裙摆' @('V17    修改前','V18    修改后') @('v17-wrap','v18-wrap') 600 876 2
New-ComparisonSheet 'angles' '侧面与背面' @('前侧 43°','侧面 90°','后侧 155°') @('v18-turn','v18-profile','v18-train') 494 830 3
New-ComparisonSheet 'close' '缎面与金饰' @('V17    上衣','V18    上衣','V17    腰线','V18    腰线') @('v17-bodice','v18-bodice','v17-hip','v18-hip') 650 512 2
New-ComparisonSheet 'jewels' '配饰细节' @('发簪与耳坠','颈圈','手镯','脚链') @('v18-pin','v18-collar','v18-cuff','v18-ankle') 557 555 2
New-ComparisonSheet 'shapes' '灰模与接缝' @('正面','斜侧','背面') @('v18-clay-swim','v18-clay-turn','v18-clay-back') 488 619 3
New-ComparisonSheet 'motion' '转身与迈步' @('站立','左转','右转','迈步背面','反向迈步','闭眼复位') @('v18-pose0','v18-pose1','v18-pose2','v18-pose3','v18-pose4','v18-pose5') 388 579 3
