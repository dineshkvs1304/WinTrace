param(
    [string]$Compiler = "D:\DevTools\msys64\ucrt64\bin\g++.exe"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot

Push-Location $root

try {
    if (-not (Test-Path $Compiler)) {
        throw "C++ compiler not found: $Compiler"
    }

    $compilerDirectory = Split-Path -Parent $Compiler
    $env:Path = "$compilerDirectory;$env:Path"

    New-Item -ItemType Directory `
        -Path "native\bin" -Force | Out-Null

    Write-Host "Building WinTrace native collector..."

    & $Compiler `
        -std=c++17 `
        -O2 `
        -Wall `
        -Wextra `
        -Wpedantic `
        -Werror `
        -D_WIN32_WINNT=0x0A00 `
        -static `
        -static-libgcc `
        -static-libstdc++ `
        -I "native\include" `
        "native\src\main.cpp" `
        "native\src\system_metrics.cpp" `
        -o "native\bin\wintrace-native.exe" `
        -lpsapi

    if ($LASTEXITCODE -ne 0) {
        throw "Native build failed with exit code $LASTEXITCODE"
    }

    Write-Host "Build completed successfully." -ForegroundColor Green

    Get-Item "native\bin\wintrace-native.exe" |
        Select-Object Name, Length
}
finally {
    Pop-Location
}
