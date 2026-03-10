$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Program Files\LobsterAI\resources\python-win\python.exe"
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
$script = "scripts/run_wzry_browser_sample.py"
$cdpUrl = "http://127.0.0.1:9222"
$targetUrl = "https://www.jiaoyimao.com/jg1002416/f1724247-c1724248/o110/?rId=107&enforcePlat=2&newPage=true"
$userDataDir = Join-Path $env:TEMP "chrome-cdp-test"

try {
    Invoke-WebRequest -UseBasicParsing "$cdpUrl/json/version" -TimeoutSec 3 | Out-Null
} catch {
    Start-Process $chrome "--remote-debugging-port=9222 --user-data-dir=$userDataDir $targetUrl"
    Start-Sleep -Seconds 8
}

Set-Location $projectRoot
$runner = @"
import runpy
import sys

sys.path.insert(0, 'src')
sys.argv = [
    r'$script',
    '--cdp-url', '$cdpUrl',
    '--max-pages', '30',
    '--min-loaded-batches-before-stop', '30',
    '--manual-grace-seconds', '0',
]
runpy.run_path(r'$script', run_name='__main__')
"@

$runner | & $python -
