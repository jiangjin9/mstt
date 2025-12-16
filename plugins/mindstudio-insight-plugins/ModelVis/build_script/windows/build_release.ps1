# build_release.ps1
# 用法：
#   .\build_release.ps1
#   .\build_release.ps1 -SettingsPath "path\to\settings.xml"

param(
    [string]$SettingsPath
)

# 保存原始工作目录
$OriginalLocation = Get-Location

try {
    # 获取当前脚本目录：ModelVis/build/windows
    $ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

    # 定位到 ModelVis 目录（向上两级）
    $BuildDir = Split-Path -Parent $ScriptDir      # ModelVis/build
    $ModelVisDir = Split-Path -Parent $BuildDir    # ModelVis

    # 1. 调用 install_ELK.ps1（同目录）
    $InstallScript = Join-Path $ScriptDir "install_ELK.ps1"
    if (-Not (Test-Path $InstallScript)) {
        Write-Error "install_ELK.ps1 not found at: $InstallScript"
        exit 1
    }

    Write-Host "🚀 Step 1: Building and installing ELKRunner..." -ForegroundColor Cyan
    if ($SettingsPath) {
        & $InstallScript -SettingsPath $SettingsPath
    } else {
        & $InstallScript
    }

    if ($LASTEXITCODE -ne 0) {
        Write-Error "install_ELK.ps1 failed!"
        exit 1
    }

    # 2. 进入 app 目录
    $AppDir = Join-Path $ModelVisDir "app"
    if (-Not (Test-Path $AppDir)) {
        Write-Error "Tauri app directory not found: $AppDir"
        exit 1
    }

    Set-Location $AppDir

    # 3. npm install
    Write-Host "📦 Step 2: Running pnpm install..." -ForegroundColor Cyan
    npm install pnpm
    pnpm install
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pnpm install failed!"
        exit 1
    }

    # 4. npm run tauri-release
    Write-Host "⚙️ Step 3: Running pnpm run tauri-release..." -ForegroundColor Cyan
    pnpm run tauri-release
    if ($LASTEXITCODE -ne 0) {
        Write-Error "pnpm run tauri-release failed!"
        exit 1
    }

    Write-Host "✅ Release build completed successfully!" -ForegroundColor Green

} finally {
    # 恢复原始目录
    Set-Location $OriginalLocation
}