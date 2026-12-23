param([switch]$ReferenceOnly)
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
 $g.DrawString('DAJI     /     MODEL STUDY                                       V.13',$small,$muted,35,70)
 for($i=0;$i -lt $images.Count;$i++){
  $x=[int](34+($i%$columns)*($width+14)); $y=[int](106+[Math]::Floor($i/$columns)*($height+62))
  $src=[Drawing.Image]::FromFile((Join-Path $rev ($images[$i]+'.png')))
  $brush=if($images[$i].StartsWith('v13-')){$gold}else{$muted}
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


New-ComparisonSheet 'jaw' '下颌与肤色   ·   同光位对照' @('V12    正面','V12    侧面','V12    仰头','V13    正面','V13    侧面','V13    仰头') @('v12-fixed0','v12-fixedside','v12-tilt1','v13-fixed0','v13-fixedside','v13-tilt1') 512 459 3
New-ComparisonSheet 'lift' '仰头时的下巴与颈部' @('V12    仰头','V12    左转','V12    右转','V13    仰头','V13    左转','V13    右转') @('v12-tilt0','v12-tilt3','v12-tilt5','v13-tilt0','v13-tilt3','v13-tilt5') 526 474 3
New-ComparisonSheet 'reference' '面部设定与实模' @('原设定    正面','V12    正面','V13    正面','原设定    侧面','V12    侧面','V13    侧面') @('front-reference','v12-fixed0','v13-fixed0','side-reference','v12-fixedside','v13-fixedside') 536 457 3
New-ComparisonSheet 'fresh' '肤色与妆面' @('V12    调整前','V13    调整后') @('v12-beauty','v13-beauty') 605 754 2
New-ComparisonSheet 'angle' '斜侧面与逆向布光' @('V12    45°','V12    仰视','V12    另一侧打光','V13    45°','V13    仰视','V13    另一侧打光') @('v12-fixed45','v12-low','v12-opposite','v13-fixed45','v13-low','v13-opposite') 475 488 3
New-ComparisonSheet 'detail' '下颌近景' @('V12    仰头','V13    仰头','V12    转头说话','V13    转头说话') @('v12-tilt3','v13-tilt3','v12-tilt5','v13-tilt5') 569 513 2
if(Test-Path "$rev/v13-gaze11.png"){New-ComparisonSheet 'gaze' '视线、眨眼和俯仰' @('左看','闭眼过渡','闭眼','右看','向上看','侧面闭眼过渡','侧面闭眼','向下看','低头 A','低头 B','仰头 A','仰头 B') @(0..11|ForEach-Object{"v13-gaze$_"}) 344 325 4}
