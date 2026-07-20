$ErrorActionPreference = "Stop"

$script:RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..\..")
$script:Wrapper = Join-Path $script:RepoRoot ".codex\skills\imagegen-config\scripts\invoke_imagegen.ps1"
$script:Failures = New-Object System.Collections.Generic.List[string]

function Add-Failure {
    param([string]$Name, [string]$Message)
    $script:Failures.Add("${Name}: ${Message}")
}

function Assert-True {
    param([string]$Name, [bool]$Condition, [string]$Message)
    if (-not $Condition) {
        Add-Failure -Name $Name -Message $Message
    }
}

function Assert-Equal {
    param([string]$Name, $Actual, $Expected, [string]$Message)
    if ($Actual -ne $Expected) {
        Add-Failure -Name $Name -Message "$Message Expected=[$Expected] Actual=[$Actual]"
    }
}

function New-TestCodexHome {
    param([int]$ExitCode = 0)

    $root = Join-Path ([System.IO.Path]::GetTempPath()) ("imagegen-config-test-" + [System.Guid]::NewGuid().ToString("N"))
    $scriptDir = Join-Path $root "skills\.system\imagegen\scripts"
    New-Item -ItemType Directory -Force -Path $scriptDir | Out-Null

    $stub = Join-Path $scriptDir "image_gen.py"
    @"
import json
import os
import sys

payload = {
    "base_url": os.environ.get("OPENAI_BASE_URL"),
    "api_key_present": bool(os.environ.get("OPENAI_API_KEY")),
    "args": sys.argv[1:],
}
print(json.dumps(payload, sort_keys=True))
sys.exit($ExitCode)
"@ | Set-Content -LiteralPath $stub -Encoding UTF8

    return $root
}

function Invoke-WrapperForTest {
    param(
        [string]$CodexHome,
        [string]$BaseUrl,
        [string]$ApiKey,
        [string[]]$ArgsList = @()
    )

    $oldCodexHome = $env:CODEX_HOME
    $oldBaseUrl = $env:IMAGEGEN_BASE_URL
    $oldApiKey = $env:IMAGEGEN_API_KEY
    $oldOpenAIBaseUrl = $env:OPENAI_BASE_URL
    $oldOpenAIKey = $env:OPENAI_API_KEY
    $oldErrorActionPreference = $ErrorActionPreference

    try {
        $env:CODEX_HOME = $CodexHome
        $env:IMAGEGEN_BASE_URL = $BaseUrl
        $env:IMAGEGEN_API_KEY = $ApiKey
        Remove-Item Env:\OPENAI_BASE_URL -ErrorAction SilentlyContinue
        Remove-Item Env:\OPENAI_API_KEY -ErrorAction SilentlyContinue

        $ErrorActionPreference = "Continue"
        $output = & powershell -NoProfile -ExecutionPolicy Bypass -File $script:Wrapper @ArgsList 2>&1
        $exitCode = $LASTEXITCODE
        return [pscustomobject]@{
            ExitCode = $exitCode
            Output = ($output | ForEach-Object { $_.ToString() }) -join "`n"
        }
    }
    finally {
        $env:CODEX_HOME = $oldCodexHome
        $env:IMAGEGEN_BASE_URL = $oldBaseUrl
        $env:IMAGEGEN_API_KEY = $oldApiKey
        $env:OPENAI_BASE_URL = $oldOpenAIBaseUrl
        $env:OPENAI_API_KEY = $oldOpenAIKey
        $ErrorActionPreference = $oldErrorActionPreference
    }
}

function Get-JsonPayload {
    param([string]$Output)
    $line = ($Output -split "`n" | Where-Object { $_ -match '^\{' } | Select-Object -First 1)
    if ([string]::IsNullOrWhiteSpace($line)) {
        return $null
    }
    return $line | ConvertFrom-Json
}

function Run-Test {
    param([string]$Name, [scriptblock]$Body)
    try {
        & $Body
    }
    catch {
        Add-Failure -Name $Name -Message $_.Exception.Message
    }
}

Run-Test "maps configuration to child environment" {
    $codexRoot = New-TestCodexHome
    try {
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "https://gateway.example/v1" -ApiKey "sk-test-secret" -ArgsList @("generate", "--prompt", "hello")
        $payload = Get-JsonPayload -Output $result.Output
        Assert-Equal $Name $result.ExitCode 0 "wrapper should exit successfully."
        Assert-Equal $Name $payload.base_url "https://gateway.example/v1" "OPENAI_BASE_URL should be mapped."
        Assert-True $Name $payload.api_key_present "OPENAI_API_KEY should be present."
        Assert-True $Name (-not $result.Output.Contains("sk-test-secret")) "wrapper output must not expose the API key."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Run-Test "forwards cli arguments unchanged" {
    $codexRoot = New-TestCodexHome
    try {
        $args = @("generate", "--prompt", "a b", "--size", "1024x1024", "--out", "tmp/out.png")
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "https://gateway.example/v1" -ApiKey "sk-test-secret" -ArgsList $args
        $payload = Get-JsonPayload -Output $result.Output
        Assert-Equal $Name ($payload.args -join "|") ($args -join "|") "CLI arguments should be unchanged."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Run-Test "fails live call when base url is missing" {
    $codexRoot = New-TestCodexHome
    try {
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "" -ApiKey "sk-test-secret" -ArgsList @("generate", "--prompt", "hello")
        Assert-Equal $Name $result.ExitCode 2 "missing base URL should exit 2."
        Assert-True $Name $result.Output.Contains("IMAGEGEN_BASE_URL") "error should name IMAGEGEN_BASE_URL."
        Assert-True $Name (-not $result.Output.Contains("sk-test-secret")) "error must not expose the API key."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Run-Test "fails live call when api key is missing" {
    $codexRoot = New-TestCodexHome
    try {
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "https://gateway.example/v1" -ApiKey "" -ArgsList @("generate", "--prompt", "hello")
        Assert-Equal $Name $result.ExitCode 2 "missing key should exit 2."
        Assert-True $Name $result.Output.Contains("IMAGEGEN_API_KEY") "error should name IMAGEGEN_API_KEY."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Run-Test "allows dry run without api key" {
    $codexRoot = New-TestCodexHome
    try {
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "https://gateway.example/v1" -ApiKey "" -ArgsList @("generate", "--dry-run", "--prompt", "hello")
        $payload = Get-JsonPayload -Output $result.Output
        Assert-Equal $Name $result.ExitCode 0 "dry run should not require IMAGEGEN_API_KEY."
        Assert-Equal $Name $payload.base_url "https://gateway.example/v1" "dry run should still map base URL."
        Assert-True $Name (-not $payload.api_key_present) "dry run should not synthesize an API key."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Run-Test "propagates child exit code" {
    $codexRoot = New-TestCodexHome -ExitCode 37
    try {
        $result = Invoke-WrapperForTest -CodexHome $codexRoot -BaseUrl "https://gateway.example/v1" -ApiKey "sk-test-secret" -ArgsList @("generate", "--prompt", "hello")
        Assert-Equal $Name $result.ExitCode 37 "wrapper should propagate child exit code."
    }
    finally {
        Remove-Item -LiteralPath $codexRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}

if ($script:Failures.Count -gt 0) {
    Write-Host "FAIL"
    $script:Failures | ForEach-Object { Write-Host $_ }
    exit 1
}

Write-Host "PASS"
exit 0
