$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Program Files\LobsterAI\resources\python-win\python.exe"
$script = "scripts/send_wzry_daily_feishu.py"

Set-Location $projectRoot
$runner = @"
import runpy
import sys

sys.path.insert(0, 'src')
sys.argv = [r'$script']
runpy.run_path(r'$script', run_name='__main__')
"@

$runner | & $python -
