#!/usr/bin/env pwsh
<#
.SYNOPSIS
    一条命令把本仓库发到 GitHub。

.DESCRIPTION
    不依赖 `gh auth login`（那个走 keyring，token 一过期就得手动重登）。
    这里直接吃一个 Personal Access Token，走 REST 建仓库 + git push，
    失败时给出明确原因。

    需要的 token 权限（fine-grained PAT）：
      - Repository access: All repositories（或指定 owner）
      - Permissions → Contents: Read and write
      - Permissions → Administration: Read and write   ← 建仓库要这个
    经典 PAT 勾 `repo` 一个就够。

.PARAMETER Token
    GitHub PAT。不给就读环境变量 GITHUB_TOKEN / GH_TOKEN。

.PARAMETER Owner
    仓库归属。默认取 token 对应账号。

.PARAMETER Name
    仓库名，默认 gopeed-download-skill。

.PARAMETER Private
    建成私有仓库。

.EXAMPLE
    $env:GITHUB_TOKEN = 'ghp_xxx'
    ./push.ps1
#>
[CmdletBinding()]
param(
    [string]$Token,
    [string]$Owner,
    [string]$Name = 'gopeed-download-skill',
    [switch]$Private
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not $Token) { $Token = $env:GITHUB_TOKEN }
if (-not $Token) { $Token = $env:GH_TOKEN }
if (-not $Token) {
    Write-Host "缺少 token。" -ForegroundColor Yellow
    Write-Host "  `$env:GITHUB_TOKEN = 'ghp_...'; ./push.ps1"
    Write-Host "  或  ./push.ps1 -Token ghp_..."
    exit 2
}

$apiHeaders = @{
    Authorization          = "Bearer $Token"
    Accept                 = 'application/vnd.github+json'
    'User-Agent'           = 'gopeed-download-skill'
    'X-GitHub-Api-Version' = '2022-11-28'
}

# ---- 1. 验证 token
Write-Host "[1/5] 验证 token ..." -ForegroundColor Cyan
try {
    $me = Invoke-RestMethod -Uri 'https://api.github.com/user' -Headers $apiHeaders -TimeoutSec 25
} catch {
    $code = $_.Exception.Response.StatusCode.value__
    Write-Host "  token 无效（HTTP $code）。重新生成一个 PAT。" -ForegroundColor Red
    Write-Host "  https://github.com/settings/tokens" -ForegroundColor DarkGray
    exit 3
}
if (-not $Owner) { $Owner = $me.login }
Write-Host "  OK  $($me.login)" -ForegroundColor Green

# ---- 2. 建仓库（已存在则复用）
Write-Host "[2/5] 确保仓库 $Owner/$Name 存在 ..." -ForegroundColor Cyan
$repoUrl = "https://api.github.com/repos/$Owner/$Name"
$exists = $true
try { Invoke-RestMethod -Uri $repoUrl -Headers $apiHeaders -TimeoutSec 25 | Out-Null }
catch { $exists = $false }

if ($exists) {
    Write-Host "  已存在，直接推" -ForegroundColor Green
} else {
    $body = @{
        name        = $Name
        description = 'Use local Gopeed as the downloader: auto-locate install, auto-enable MCP, download whole ModelScope repos'
        private     = [bool]$Private
        has_issues  = $true
        has_wiki    = $false
    } | ConvertTo-Json
    try {
        Invoke-RestMethod -Uri 'https://api.github.com/user/repos' -Method Post `
            -Headers $apiHeaders -Body $body -ContentType 'application/json' -TimeoutSec 30 | Out-Null
        Write-Host "  已创建" -ForegroundColor Green
    } catch {
        Write-Host "  创建失败: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "  fine-grained PAT 需要 Administration: Read and write 权限。" -ForegroundColor Yellow
        exit 4
    }
}

# ---- 3. 本地提交
Write-Host "[3/5] 检查本地提交 ..." -ForegroundColor Cyan
if (-not (Test-Path (Join-Path $root '.git'))) {
    git init -b main | Out-Null
}
git config user.name  $Owner
git config user.email "$Owner@users.noreply.github.com"
git add -A
$dirty = git status --porcelain
if ($dirty) {
    git commit -q -m "chore: update"
    Write-Host "  已提交本地改动" -ForegroundColor Green
} else {
    Write-Host "  工作区干净" -ForegroundColor Green
}

# ---- 4. 设置远程
Write-Host "[4/5] 设置远程 ..." -ForegroundColor Cyan
$pushUrl = "https://x-access-token:$Token@github.com/$Owner/$Name.git"
git remote remove origin 2>$null
git remote add origin $pushUrl
Write-Host "  origin → https://github.com/$Owner/$Name.git" -ForegroundColor Green

# ---- 5. 推送
Write-Host "[5/5] 推送 ..." -ForegroundColor Cyan
$env:GIT_TERMINAL_PROMPT = '0'
git push -u origin main 2>&1 | ForEach-Object {
    # 别把 token 打到终端上
    ($_ -replace 'https://[^@]*@', 'https://') | Write-Host
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "  推送失败。" -ForegroundColor Red
    Write-Host "  常见原因：token 缺 Contents: Read and write。" -ForegroundColor Yellow
    exit 5
}

# 推完把带 token 的 URL 换回干净地址，别留在 .git/config 里
git remote set-url origin "https://github.com/$Owner/$Name.git"

Write-Host ""
Write-Host "完成 → https://github.com/$Owner/$Name" -ForegroundColor Green
exit 0
