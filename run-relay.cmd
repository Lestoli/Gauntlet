@echo off
rem Gauntlet's relay server on this PC: the small program online sessions talk through.
rem Keep this window open while people are playing; closing it stops the server.
setlocal
cd /d "%~dp0"
set PORT=49004

echo Building the relay (first run takes a moment)...
dotnet build AnoMech.Relay.Host\AnoMech.Relay.Host.csproj -c Release -v q --nologo
if errorlevel 1 (
  echo.
  echo The relay did not build. Copy what is above and send it over.
  pause
  exit /b 1
)

echo.
echo Asking the router to open port %PORT% (works only if the router has UPnP turned on)...
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$port=%PORT%; $ip=(Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | Select-Object -First 1).IPv4Address.IPAddress;" ^
  "try { $nat=New-Object -ComObject HNetCfg.NATUPnP; $maps=$nat.StaticPortMappingCollection; if($null -eq $maps){ throw 'no UPnP router answered' }; try { $maps.Remove($port,'TCP') } catch {}; [void]$maps.Add($port,'TCP',$port,$ip,$true,'Gauntlet relay'); Write-Host ('  Router: port ' + $port + ' now forwards to this PC (' + $ip + ').') -ForegroundColor Green }" ^
  "catch { Write-Host ('  Router did not open the port by itself (' + $_.Exception.Message + ').') -ForegroundColor Yellow; Write-Host ('  Forward TCP port ' + $port + ' to ' + $ip + ' in the router''s settings for people outside your home.') -ForegroundColor Yellow };" ^
  "try { $pub=(Invoke-RestMethod -Uri 'https://api.ipify.org' -TimeoutSec 5) } catch { $pub='<your public IP>' };" ^
  "Write-Host ''; Write-Host 'Address to give your testers (Multiplayer screen, Server field):' -ForegroundColor Cyan; Write-Host ('  ' + $pub + ':' + $port) -ForegroundColor Cyan; Write-Host 'You yourself, on this PC, use:  127.0.0.1:%PORT%' -ForegroundColor Cyan; Write-Host ''"

echo If Windows asks whether to allow the relay through the firewall, allow it (tick Private and Public).
echo.
dotnet AnoMech.Relay.Host\bin\Release\net10.0\AnoMech.Relay.Host.dll --port %PORT%
echo.
echo The relay stopped.
pause
