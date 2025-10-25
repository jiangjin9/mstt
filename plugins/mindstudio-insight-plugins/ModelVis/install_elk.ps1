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
    # 获取当前脚本所在目录（ModelVis）
    $ModelVisDir = Split-Path -Parent $MyInvocation.MyCommand.Definition

    # 定位到同级目录 ELKRunner
    $ParentDir = Split-Path -Parent $ModelVisDir
    $ELKRunnerDir = Join-Path $ParentDir "ELKRunner"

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

    # 进入 ELKRunner 目录
    Set-Location $ELKRunnerDir

    # 执行 mvn install
    Write-Host "Executing mvn install (installing dependencies)..." -ForegroundColor Cyan
    mvn @MavenArgs install -DskipTests
    if ($LASTEXITCODE -ne 0) {
        Write-Error "mvn install failed!"
        exit 1
    }

    # 执行 native 编译
    Write-Host "Executing mvn clean -Pnative native:compile..." -ForegroundColor Cyan
    mvn @MavenArgs clean -Pnative native:compile
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Native compilation failed!"
        exit 1
    }

    # 拼接生成的可执行文件路径（兼容 PowerShell 5.1）
    $NativeExePath = Join-Path (Join-Path $ELKRunnerDir "target") "ELKRunner.exe"

    if (-Not (Test-Path $NativeExePath)) {
        Write-Error "Generated ELKRunner.exe not found: $NativeExePath"
        exit 1
    }

    # 目标路径：ModelVis/app/src-tauri/bin/elk-x86_64-pc-windows-msvc.exe
    $TargetBinDir = Join-Path (Join-Path (Join-Path $ModelVisDir "app") "src-tauri") "bin"
    $TargetExePath = Join-Path $TargetBinDir "elk-x86_64-pc-windows-msvc.exe"

    # 创建目标目录（如果不存在）
    if (-Not (Test-Path $TargetBinDir)) {
        New-Item -ItemType Directory -Path $TargetBinDir -Force | Out-Null
    }

    # 复制文件
    Write-Host "Copying and renaming executable to: $TargetExePath" -ForegroundColor Green
    Copy-Item -Path $NativeExePath -Destination $TargetExePath -Force

    Write-Host "✅ Build completed! Executable placed at: $TargetExePath" -ForegroundColor Green

} finally {
    # 无论成功或失败，都静默切回原始目录（无输出）
    Set-Location $OriginalLocation
}