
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.15',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v15-')){$gold}else{$muted}
  $g.DrawString($labels[$i],$small,$brush,($x+1),$y)
  $y+=36
  $g.FillRectangle($tile,$x,$y,$width,$height)
  if($fileName -eq 'lower'){
   $left=@(139,118,112)[$i%3]
   $area=[Drawing.Rectangle]::new($left,355,640,400)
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


New-ComparisonSheet 'shape' '正面、45° 与侧面' @('V14   正面','V14    45°','V14    侧面','V15   正面','V15   45°','V15    侧面') @('v14-fixed0','v14-fixed45','v14-fixedside','v15-fixed0','v15-fixed45','v15-fixedside') 526 449 3
New-ComparisonSheet 'lift' '仰头时的下巴与颈部' @('V14    仰头','V14    左转','V14    右转','V15    仰头','V15    左转','V15    右转') @('v14-tilt0','v14-tilt3','v14-tilt5','v15-tilt0','v15-tilt3','v15-tilt5') 526 474 3
New-ComparisonSheet 'reference' '面部设定与实模' @('原设定    正面','V14    正面','V15    正面','原设定    侧面','V14    侧面','V15    侧面') @('front-reference','v14-fixed0','v15-fixed0','side-reference','v14-fixedside','v15-fixedside') 536 457 3
New-ComparisonSheet 'fresh' '肤色与妆面' @('V14    调整前','V15    调整后') @('v14-beauty','v15-beauty') 605 754 2
New-ComparisonSheet 'angle' '斜侧面与逆向布光' @('V14    45°','V14    仰视','V14    另一侧打光','V15    45°','V15    仰视','V15    另一侧打光') @('v14-fixed45','v14-low','v14-opposite','v15-fixed45','v15-low','v15-opposite') 475 488 3
New-ComparisonSheet 'detail' '下颌近景' @('V14    仰头','V15    仰头','V14    转头说话','V15    转头说话') @('v14-tilt3','v15-tilt3','v14-tilt5','v15-tilt5') 569 513 2
if(Test-Path "$rev/v15-gaze11.png"){New-ComparisonSheet 'gaze' '视线、眨眼和俯仰' @('左看','闭眼过渡','闭眼','右看','向上看','侧面闭眼过渡','侧面闭眼','向下看','低头 A','低头 B','仰头 A','仰头 B') @(0..11|ForEach-Object{"v15-gaze$_"}) 344 325 4}

New-ComparisonSheet 'clay' '侧脸灰模' @('V14   正面','V14   45°','V14   侧面','V15   正面','V15   45°','V15   侧面') @('v14-clay-front','v14-clay-half','v14-clay-side','v15-clay-front','v15-clay-half','v15-clay-side') 420 438 3

if(Test-Path "$rev/v15-fit-90.png"){New-ComparisonSheet 'both' '两侧脸颊与下颌线' @('V15     左侧面','V15     斜侧 45°','V15     正面','V15     斜侧 45°','V15     右侧面') @('v15-fit-90','v15-fit-45','v15-fixed0','v15-fixed45','v15-fixedside') 380 324 5}

if(Test-Path "$rev/v15-fullface90.png"){New-ComparisonSheet "portrait" "面部与发型" @("V15    正面","V15    45°","V15    侧面") @("v15-fullface0","v15-fullface45","v15-fullface90") 492 630 3}


New-ComparisonSheet 'lower' '脸颊、唇下与下巴细节' @('V14   正面','V14   45°','V14   侧面','V15   正面','V15   45°','V15   侧面') @('v14-fixed0','v14-fixed45','v14-fixedside','v15-fixed0','v15-fixed45','v15-fixedside') 560 350 3

New-ComparisonSheet 'profile' '侧脸轮廓' @('原设定','V14    修改前','V15    修改后') @('side-reference','v14-fixedside','v15-fixedside') 582 496 3
