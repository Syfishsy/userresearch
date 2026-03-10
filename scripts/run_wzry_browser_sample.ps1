$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = "C:\Program Files\LobsterAI\resources\python-win\python.exe"
$script = "scripts/run_wzry_browser_sample.py"
$maxPages = if ($args.Length -ge 1) { $args[0] } else { "10" }
$manualGraceSeconds = if ($args.Length -ge 2) { $args[1] } else { "300" }
$userDataDir = if ($args.Length -ge 3) { $args[2] } else { "" }
$profileDirectory = if ($args.Length -ge 4) { $args[3] } else { "" }
$listingUrl = if ($args.Length -ge 5) { $args[4] } else { "" }
$cdpUrl = if ($args.Length -ge 6) { $args[5] } else { "" }
$minLoadedBatchesBeforeStop = if ($args.Length -ge 7) { $args[6] } else { "10" }

Set-Location $projectRoot
$runner = @"
import runpy
import sys

sys.path.insert(0, 'src')
sys.argv = [r'$script', '--max-pages', '$maxPages', '--manual-grace-seconds', '$manualGraceSeconds', '--min-loaded-batches-before-stop', '$minLoadedBatchesBeforeStop']
if r'$userDataDir':
    sys.argv.extend(['--user-data-dir', r'$userDataDir'])
if r'$profileDirectory':
    sys.argv.extend(['--profile-directory', r'$profileDirectory'])
if r'$listingUrl':
    sys.argv.extend(['--listing-url', r'$listingUrl'])
if r'$cdpUrl':
    sys.argv.extend(['--cdp-url', r'$cdpUrl'])
runpy.run_path(r'$script', run_name='__main__')
"@

$runner | & $python -
