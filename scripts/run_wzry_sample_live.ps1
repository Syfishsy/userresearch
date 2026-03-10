$ErrorActionPreference = "Stop"

$python = "C:\Program Files\LobsterAI\resources\python-win\python.exe"
$repoRoot = "E:\AI\交易猫爬取"
$srcPath = Join-Path $repoRoot "src"

& $python -c @"
import sys
sys.path.append(r"$srcPath")
from jiaoyimao_heat.wzry_runner import WzrySamplingConfig, run_wzry_sampling, save_sampling_summary

result = run_wzry_sampling(WzrySamplingConfig())
save_sampling_summary(result, r"$repoRoot\data\summaries")
print(result["sample_batch_id"])
"@
