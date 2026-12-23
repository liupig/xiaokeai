$ErrorActionPreference='Stop'
$rev=Join-Path (Split-Path -Parent $PSScriptRoot) 'review'
$layout=(Get-Content -LiteralPath "$PSScriptRoot/sheets.ps1" -Raw -Encoding utf8).Split("New-ComparisonSheet 'shape'")[0]
. ([ScriptBlock]::Create($layout.Replace('$rev=Join-Path (Split-Path -Parent $PSScriptRoot) ''review''','')))
if(Test-Path "$rev/v16-sound-recover.png"){
 New-ComparisonSheet 'phonemes' '发音、眉眼与复位' @('啊','衣','乌','诶','哦','蹙眉','生气','惊讶','复位') @('v16-sound-a','v16-sound-i','v16-sound-u','v16-sound-e','v16-sound-o','v16-sound-worried','v16-sound-stern','v16-sound-startled','v16-sound-recover') 395 337 3
}
New-ComparisonSheet 'mood' '原画与表情' @('原设定    正面','V15    修改前','V16    自然','V16    半闭眼','V16    闭眼合唇','V16    微笑') @('front-reference','v15-mood-rest','v16-mood-rest','v16-mood-soft','v16-mood-sleep','v16-mood-smile') 510 435 3
New-ComparisonSheet 'expression' '闭眼与微笑' @('V15    自然','V15    闭眼','V15    笑眼','V16    自然','V16    闭眼','V16    笑眼') @('v15-mood-rest','v15-mood-closed','v15-mood-happy','v16-mood-rest','v16-mood-closed','v16-mood-happy') 497 424 3
New-ComparisonSheet 'angles' '闭眼时的睫毛和面部轮廓' @('V16    正面','V16    斜侧面','V16    侧面') @('v16-mood-closed','v16-mood-closed45','v16-mood-closed90') 511 436 3
New-ComparisonSheet 'contact' '口型与神态' @('自然','轻闭双唇','微笑','半闭眼','合眼','笑眼','左眨眼','右眨眼','抬眉','轻闭双唇  45°','说话','笑着说话') @('v16-mood-rest','v16-mood-seal','v16-mood-smile','v16-mood-soft','v16-mood-sleep','v16-mood-happy','v16-mood-wink','v16-mood-leftwink','v16-mood-raised','v16-mood-seal45','v16-mood-speech','v16-mood-laugh') 405 346 3
New-ComparisonSheet 'mouth' '唇峰、唇缝和下巴' @('原设定','V15    修改前','V16    修改后') @('front-reference','v15-fixed0','v16-fixed0') 520 400 3
New-ComparisonSheet 'mood-final' '正脸与闭眼' @('V16    自然','V16    闭眼合唇','V16    斜侧微笑') @('v16-mood-rest','v16-mood-sleep','v16-mood-grin') 536 458 3

if((Test-Path "$rev/evening.png") -and (Test-Path "$rev/repose.png")){
 New-ComparisonSheet 'portraits' '月下特写' @('V16     自然','V16     闭眼合唇') @('evening','repose') 672 784 2
}
