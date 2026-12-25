[CmdletBinding()]
param([string]$Workspace = (Get-Location).Path)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Workspace).Path
$codex = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }

function Find-Live2DLocalPaths {
    param([string[]]$Candidates, [string]$Marker = '')
    $seen = @{}
    foreach ($item in $Candidates) {
        if (-not $item) { continue }
        $probe = if ($Marker) { Join-Path $item $Marker } else { $item }
        if (Test-Path -LiteralPath $probe -PathType Leaf) {
            $node = Get-Item -LiteralPath $item
            $path = if ($node.Name -notmatch '^python' -and $node.LinkType -and $node.PSObject.Methods['ResolveLinkTarget']) {
                $node.ResolveLinkTarget($true).FullName
            } else { $node.FullName }
            if (-not $seen.ContainsKey($path)) {
                $seen[$path] = $true
                $path
            }
        }
    }
}

$configFile = Join-Path $codex 'live2d-runtime/local.json'
$cfg = if (Test-Path -LiteralPath $configFile) { Get-Content -LiteralPath $configFile -Encoding UTF8 -Raw | ConvertFrom-Json }
$cores = @($env:CUBISM_CORE, $cfg.CUBISM_CORE)
foreach ($dir in @("$root/.live-tools", $root)) {
    if (Test-Path -LiteralPath $dir -PathType Container) {
        foreach ($sdk in Get-ChildItem -LiteralPath $dir -Filter 'CubismSdkForWeb*' -Directory) {
            $cores += Join-Path $sdk.FullName 'Core/live2dcubismcore.min.js'
        }
    }
}
[pscustomobject]@{
    COMFY_PYTHON = @(Find-Live2DLocalPaths @($env:COMFY_PYTHON, $cfg.COMFY_PYTHON, "$root/python_embeded/python.exe",
        "$root/python_embedded/python.exe", "$root/ComfyUI_windows_portable/python_embeded/python.exe",
        "$root/ComfyUI/.venv/Scripts/python.exe", "$root/ComfyUI/ComfyUI/.venv/Scripts/python.exe",
        "$root/ComfyUI/ComfyUI/.venv/bin/python",
        "$root/ComfyUI/.venv/bin/python", "$root/ComfyUI/venv/bin/python", "$root/ComfyUI/venv/Scripts/python.exe"))
    LIVE2D_THA4_WEIGHTS = @(Find-Live2DLocalPaths @($env:LIVE2D_THA4_WEIGHTS, $cfg.LIVE2D_THA4_WEIGHTS) 'upscaler.pt')
    LIVE2D_DEVICE = if ($env:LIVE2D_DEVICE) { $env:LIVE2D_DEVICE } elseif ($cfg.LIVE2D_DEVICE) { $cfg.LIVE2D_DEVICE } else { 'auto' }
    Python = @(Find-Live2DLocalPaths @($cfg.Python, "$root/.easy-env/Scripts/python.exe", "$root/.venv/Scripts/python.exe",
        "$root/.easy-env/bin/python", "$root/.venv/bin/python"))
    EASYVTUBER_ROOT = @(Find-Live2DLocalPaths @($env:EASYVTUBER_ROOT, $cfg.EASYVTUBER_ROOT, "$root/EasyVtuberLive2D",
        "$root/.agents/skills/easyvtuber-live2d", "$codex/skills/easyvtuber-live2d") 'scripts/workflow.py')
    LIVE_SKILL_ROOT = @(Find-Live2DLocalPaths @($env:LIVE_SKILL_ROOT, $cfg.LIVE_SKILL_ROOT, "$codex/skills/live",
        "$root/.agents/skills/live", "$root/live") 'scripts/render.py')
    THA4_ROOT = @(Find-Live2DLocalPaths @($env:THA4_ROOT, $cfg.THA4_ROOT, "$root/tha4",
        "$root/talking-head-anime-4-demo") 'src/tha4/poser/modes/mode_07.py')
    CUBISM_CORE = @(Find-Live2DLocalPaths $cores)
}
