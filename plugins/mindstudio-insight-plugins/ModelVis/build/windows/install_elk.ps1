# install_ELK.ps1
# 用法：
#   .\install_ELK.ps1
#   .\install_ELK.ps1 -SettingsPath "path\to\settings.xml"

param(
    [string]$SettingsPath
)

# 保存原始工作目录（执行脚本前的目录）
$OriginalLocation = Get-Location

try {
    # 获取当前脚本所在目录（例如：...\some\nested\ModelVis）
    $ModelVisDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

    # 向上三级：ModelVis -> nested -> some -> project-root
    $Parent1 = Split-Path -Parent $ModelVisDir      # ...\some\nested
    $Parent2 = Split-Path -Parent $Parent1          # ...\some
    $ProjectRoot = Split-Path -Parent $Parent2      # ...\project-root

    # ELKRunner 位于项目根目录
    $ELKRunnerDir = Join-Path $ProjectRoot "ELKRunner"

    # 检查 ELKRunner 目录是否存在
    if (-Not (Test-Path $ELKRunnerDir)) {
        Write-Error "ELKRunner directory does not exist: $ELKRunnerDir"
        exit 1
    }

    # 构建 Maven 参数
    $MavenArgs = @()
    if ($SettingsPath) {
        if (Test-Path $SettingsPath) {
            Write-Host "Using specified Maven settings file: $SettingsPath" -ForegroundColor Yellow
            $MavenArgs += "-s"
            $MavenArgs += $SettingsPath
        } else {
            Write-Error "Specified settings file does not exist: $SettingsPath"
            exit 1
        }
    } else {
        Write-Host "No settings file specified; using default Maven configuration." -ForegroundColor Gray
    }

    # 进入 ELKRunner 目录（在 try 块中）
    Set-Location $ELKRunnerDir

    # 执行 mvn install
    Write-Host "Executing mvn install (installing dependencies)..." -ForegroundColor Cyan
    mvn @MavenArgs install -DskipTests
    if ($LASTEXITCODE -ne 0) {
        Write-Error "mvn install failed!"
        exit 1
    }

    # 拼接生成的可执行文件路径
    $NativeExePath = Join-Path (Join-Path $ELKRunnerDir "target") "ELKRunner.exe"

    if (-Not (Test-Path $NativeExePath)) {
        Write-Error "Generated ELKRunner.exe not found: $NativeExePath"
        exit 1
    }

    # === 根据系统架构确定目标文件名 ===
    $Arch = $env:PROCESSOR_ARCHITECTURE
    switch ($Arch) {
        "AMD64" {
            $TargetFileName = "elk-x86_64-pc-windows-msvc.exe"
        }
        "x86" {
            $TargetFileName = "elk-i686-pc-windows-msvc.exe"
        }
        "ARM64" {
            $TargetFileName = "elk-aarch64-pc-windows-msvc.exe"
        }
        default {
            Write-Error "Unsupported processor architecture: $Arch. Supported: AMD64, x86, ARM64."
            exit 1
        }
    }

    # 目标路径：ModelVis/app/src-tauri/bin/<arch>.exe
    $TargetBinDir = Join-Path (Join-Path (Join-Path $ModelVisDir "app") "src-tauri") "bin"
    $TargetExePath = Join-Path $TargetBinDir $TargetFileName

    # 创建目标目录（如果不存在）
    if (-Not (Test-Path $TargetBinDir)) {
        New-Item -ItemType Directory -Path $TargetBinDir -Force | Out-Null
    }

    # 复制文件
    Write-Host "Copying and renaming executable to: $TargetExePath" -ForegroundColor Green
    Copy-Item -Path $NativeExePath -Destination $TargetExePath -Force

    Write-Host "✅ Build completed! Executable placed at: $TargetExePath" -ForegroundColor Green

} finally {
    # 无论成功或失败，都切回原始目录（静默）
    Set-Location $OriginalLocation
}