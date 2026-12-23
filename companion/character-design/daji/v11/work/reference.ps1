Add-Type -AssemblyName System.Drawing
$orig=[Drawing.Image]::FromFile((Resolve-Path '04-head.png'))
$pic=[Drawing.Bitmap]::new(918,783);$g=[Drawing.Graphics]::FromImage($pic)
$g.InterpolationMode=[Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.DrawImage($orig,[Drawing.Rectangle]::new(0,0,918,783),[Drawing.Rectangle]::new(534,239,306,261),[Drawing.GraphicsUnit]::Pixel)
$pic.Save((Join-Path (Resolve-Path 'review') 'side-reference.png'),[Drawing.Imaging.ImageFormat]::Png)
$g.Dispose();$pic.Dispose();$orig.Dispose()
