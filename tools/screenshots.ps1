# بيصوّر شاشات التطبيق بمقاس موبايل (1080x1920) لجوجل بلاي، وبيعمل صورة العرض (1024x500)
# التشغيل: من فولدر tools اكتب   powershell -ExecutionPolicy Bypass -File screenshots.ps1
Add-Type -AssemblyName System.Drawing
$root = Split-Path $PSScriptRoot -Parent
$www = Join-Path $root "www"; $out = Join-Path $root "store\screenshots"
New-Item -ItemType Directory -Force $out | Out-Null
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe", "$env:ProgramFiles\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$utf8 = New-Object System.Text.UTF8Encoding($false)
function Crop($src, $dst, $w, $h) {
  $im = [System.Drawing.Image]::FromFile($src); $b = New-Object System.Drawing.Bitmap $w, $h; $g = [System.Drawing.Graphics]::FromImage($b)
  $g.DrawImage($im, (New-Object System.Drawing.Rectangle 0, 0, $w, $h), (New-Object System.Drawing.Rectangle 0, 0, $w, $h), 'Pixel'); $g.Dispose(); $im.Dispose()
  $b.Save($dst, [System.Drawing.Imaging.ImageFormat]::Png); $b.Dispose()
}
$screens = [ordered]@{ '00-welcome' = ''; '01-home' = 'home'; '02-ar-letters' = 'ar-letters'; '03-ar-harakat' = 'ar-harakat'; '04-ar-read' = 'ar-read'; '05-en-first' = 'en-first'; '06-math-lessons' = 'math-lessons'; '07-mental' = 'mental'; '08-abacus' = 'abacus'; '09-drills' = 'drills'; '10-hadith' = 'hadith'; '11-manners' = 'manners'; '12-teacher' = 'teacher'; '13-parents' = 'parents' }
foreach ($k in $screens.Keys) {
  $host_ = Join-Path $www "_shot.html"; $tmp = Join-Path $out "_tmp.png"
  [IO.File]::WriteAllText($host_, "<!doctype html><html><body style=`"margin:0;background:#fff`"><iframe src=`"index.html#$($screens[$k])`" style=`"border:0;width:412px;height:732px;display:block`"></iframe></body></html>", $utf8)
  & $edge --user-data-dir="$env:TEMP\edge-shots" --headless=new --disable-gpu --hide-scrollbars --blink-settings=preferredColorScheme=1 --force-device-scale-factor=2.625 --virtual-time-budget=6000 --window-size="500,732" --screenshot="$tmp" ("file:///" + ($host_ -replace '\\', '/')) 2>$null | Out-Null
  Crop $tmp (Join-Path $out "$k.png") 1080 1920; Remove-Item $tmp, $host_
  Write-Host "✓ $k"
}
$tmp = Join-Path $out "_tmp.png"; $f = Join-Path $PSScriptRoot "feature.html"
& $edge --user-data-dir="$env:TEMP\edge-shots" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=6000 --window-size="1024,500" --screenshot="$tmp" ("file:///" + ($f -replace '\\', '/')) 2>$null | Out-Null
Crop $tmp (Join-Path $root "store\feature-graphic-1024x500.png") 1024 500; Remove-Item $tmp
Write-Host "✓ feature graphic"
