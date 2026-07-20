$ErrorActionPreference = "Stop"

$ImageGenArgs = $args

function Test-HasArg {
    param(
        [string[]]$ArgsList,
        [string]$Name
    )

    return $ArgsList -contains $Name
}

$codexHome = $env:CODEX_HOME
if ([string]::IsNullOrWhiteSpace($codexHome)) {
    $codexHome = Join-Path $HOME ".codex"
}

$imageGenScript = Join-Path $codexHome "skills/.system/imagegen/scripts/image_gen.py"
if (-not (Test-Path -LiteralPath $imageGenScript)) {
    [Console]::Error.WriteLine("System imagegen CLI not found at: $imageGenScript")
    exit 127
}

$isDryRun = Test-HasArg -ArgsList $ImageGenArgs -Name "--dry-run"

if ([string]::IsNullOrWhiteSpace($env:IMAGEGEN_BASE_URL)) {
    [Console]::Error.WriteLine("Missing IMAGEGEN_BASE_URL. Set it to the OpenAI-compatible API base URL.")
    exit 2
}

if (-not $isDryRun -and [string]::IsNullOrWhiteSpace($env:IMAGEGEN_API_KEY)) {
    [Console]::Error.WriteLine("Missing IMAGEGEN_API_KEY. Set it locally before making a live image request.")
    exit 2
}

$env:OPENAI_BASE_URL = $env:IMAGEGEN_BASE_URL
if (-not [string]::IsNullOrWhiteSpace($env:IMAGEGEN_API_KEY)) {
    $env:OPENAI_API_KEY = $env:IMAGEGEN_API_KEY
}

python $imageGenScript @ImageGenArgs
exit $LASTEXITCODE
