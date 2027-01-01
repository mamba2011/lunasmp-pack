# Вставляет токен VertexCMD в config.yml DiscordSRV прямо на компьютере. Токен берётся из буфера обмена, отправляется только в Discord для проверки и никуда не записывается, кроме самого config.yml.
& {
  $ErrorActionPreference = 'Stop'
  try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}
  $dl = if ($env:DSRV_DIR) { $env:DSRV_DIR } else { Join-Path $HOME 'Downloads' }
  $utf = New-Object Text.UTF8Encoding($false)
  $src = Get-ChildItem $dl -Filter 'config*.yml' | Sort-Object LastWriteTime -Descending | Where-Object { [IO.File]::ReadAllText($_.FullName, $utf) -match '(?m)^BotToken:' } | Select-Object -First 1
  if (-not $src) { Write-Host 'Не нашёл config.yml в папке Downloads. Скачай его из канала «консоль» и запусти ещё раз.' -ForegroundColor Red; return }
  Write-Host "Конфиг: $($src.Name)"
  $text = [IO.File]::ReadAllText($src.FullName, $utf)
  if ($text -match '(?m)^DiscordConsoleChannelId:\s*"?(0{5,}|)"?\s*$') { Write-Host 'Это пустой конфиг плагина, а нужен файл из канала «консоль». Скачай его и запусти ещё раз.' -ForegroundColor Red; return }
  Read-Host 'Теперь скопируй токен на сайте Discord (Bot - Reset Token - Copy), вернись сюда и нажми Enter' | Out-Null
  $t = ((Get-Clipboard) -join '').Trim().Trim('"')
  if ($t -notmatch '^[\w-]{20,}\.[\w-]{5,}\.[\w-]{20,}$') { Write-Host 'В буфере не токен. У токена внутри две точки. Скопируй его кнопкой Copy и запусти ещё раз.' -ForegroundColor Red; return }
  $h = @{ Authorization = "Bot $t" }; $ua = 'DiscordBot (https://vertex-smp.ru, 1.0)'
  try { $me = Invoke-RestMethod 'https://discord.com/api/v10/users/@me' -Headers $h -UserAgent $ua; $app = Invoke-RestMethod 'https://discord.com/api/v10/applications/@me' -Headers $h -UserAgent $ua }
  catch { Write-Host "Discord не принял токен: $($_.Exception.Message). Нажми Reset Token ещё раз и скопируй новый." -ForegroundColor Red; return }
  Write-Host "Токен рабочий, бот: $($me.username)" -ForegroundColor Green
  if ($me.username -notmatch 'CMD') { Write-Host 'Это не VertexCMD! Токен другого бота вставлять нельзя, ничего не сохранил.' -ForegroundColor Red; $t = $null; Set-Clipboard ' '; return }
  $f = [int64]$app.flags; $miss = @()
  if (-not ($f -band 0xC000)) { $miss += 'Server Members Intent' }
  if (-not ($f -band 0xC0000)) { $miss += 'Message Content Intent' }
  $new = [regex]::Replace($text, '(?m)^BotToken:[^\r\n]*', "BotToken: `"$t`"")
  $desk = if ($env:DSRV_DIR) { $env:DSRV_DIR } else { [Environment]::GetFolderPath('Desktop') }
  $dir = Join-Path $desk 'DiscordSRV'; New-Item -ItemType Directory -Force $dir | Out-Null
  $out = Join-Path $dir 'config.yml'; [IO.File]::WriteAllText($out, $new, $utf)
  Set-Clipboard ' '; $t = $null; $h = $null
  if ($miss) { Write-Host ('ВКЛЮЧИ на странице Bot и нажми Save Changes: ' + ($miss -join ', ')) -ForegroundColor Yellow }
  Write-Host "ГОТОВО: $out" -ForegroundColor Green
  Write-Host 'Закинь этот файл в plugins/DiscordSRV/ с заменой и полностью перезапусти сервер. Потом удали его с рабочего стола.'
}
