# -*- coding: utf-8 -*-
"""Windows side of an exported patch: thin ``.bat`` launchers and the PowerShell script that does the work.

The file work is not done in batch: cmd.exe cannot tell a failed ``copy`` in a loop from a good one and
mangles paths with ``!``, ``%``, ``^`` or ``=``. Windows PowerShell 5.1 is part of every Windows 10/11.
The script is plain ASCII, because PowerShell 5.1 reads files without a byte order mark in the ANSI code page.
"""

from __future__ import annotations

PATCH_PS1 = "Patch_Files.ps1"

BAT_LAUNCHER = r"""@echo off
setlocal EnableExtensions DisableDelayedExpansion
title RenLocalizer __ACTION__ [__LANG__]
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0Patch_Files.ps1" -Action __ACTION__
set "RESULT=%ERRORLEVEL%"
echo.
if not "%RESULT%"=="0" echo [ERROR] Nothing is guaranteed to work until this problem is solved (code %RESULT%).
if not defined RENLOCALIZER_NO_PAUSE pause
exit /b %RESULT%
"""

PS1_BODY = r"""param([ValidateSet('Install', 'Uninstall')][string]$Action = 'Install')

$ErrorActionPreference = 'Stop'
$PatchRoot = $PSScriptRoot
$GameRoot = Split-Path -LiteralPath $PatchRoot
$Tools = @(__TOOLS__)
$Failed = 0

function Get-RelativeName([string]$FullName) {
    return $FullName.Substring($PatchRoot.Length).TrimStart('\')
}

function Write-Failure([string]$Name, $Problem) {
    Write-Host "[ERROR] ${Name}: $($Problem.Exception.Message)"
    $script:Failed++
}

function Install-PatchFile([string]$Name) {
    $source = Join-Path -Path $PatchRoot -ChildPath $Name
    $target = Join-Path -Path $GameRoot -ChildPath $Name
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target))
    if (-not [IO.File]::Exists("$target.ul_orig") -and -not [IO.File]::Exists("$target.ul_new")) {
        if ([IO.File]::Exists($target)) {
            # Copied under another name first: a half-written backup must never pass as the original.
            [IO.File]::Copy($target, "$target.ul_tmp", $true)
            [IO.File]::Move("$target.ul_tmp", "$target.ul_orig")
        } else {
            [IO.File]::WriteAllText("$target.ul_new", '')
        }
    }
    [IO.File]::Copy($source, $target, $true)
}

function Test-PatchFile([string]$Name) {
    $source = New-Object IO.FileInfo (Join-Path -Path $PatchRoot -ChildPath $Name)
    $target = New-Object IO.FileInfo (Join-Path -Path $GameRoot -ChildPath $Name)
    if (-not $target.Exists -or $target.Length -ne $source.Length) {
        throw 'The file is missing after the copy. An antivirus program may have removed it.'
    }
}

function Restore-GameFile([string]$Name) {
    $target = Join-Path -Path $GameRoot -ChildPath $Name
    if ([IO.File]::Exists("$target.ul_orig")) {
        [IO.File]::Copy("$target.ul_orig", $target, $true)
        [IO.File]::Delete("$target.ul_orig")
    } elseif ([IO.File]::Exists("$target.ul_new")) {
        [IO.File]::Delete($target)
        [IO.File]::Delete("$target.ul_new")
    }
}

function Remove-EmptyFolders {
    $folders = Get-ChildItem -LiteralPath $PatchRoot -Recurse -Force -Directory |
        Sort-Object -Property { $_.FullName.Length } -Descending
    foreach ($folder in $folders) {
        $target = Join-Path -Path $GameRoot -ChildPath (Get-RelativeName $folder.FullName)
        if ([IO.Directory]::Exists($target) -and -not [IO.Directory]::GetFileSystemEntries($target)) {
            try { [IO.Directory]::Delete($target) } catch { Write-Host "[INFO] Left the empty folder $target" }
        }
    }
}

Write-Host '======================================================='
Write-Host "  RenLocalizer Offline Patch: $Action [__LANG__]"
Write-Host '======================================================='
Write-Host ''

if (-not $GameRoot -or -not (Get-ChildItem -LiteralPath $GameRoot -Directory | Where-Object { $_.Name -like '*_Data' })) {
    Write-Host '[ERROR] No Unity game was found next to this folder.'
    Write-Host '[ERROR] Copy this whole patch folder into the main folder of the game'
    Write-Host '[ERROR] (where the game .exe is) and run this script again.'
    exit 1
}

Write-Host "[*] Game folder: $GameRoot"
$Names = @(Get-ChildItem -LiteralPath $PatchRoot -Recurse -Force -File |
    ForEach-Object { Get-RelativeName $_.FullName } | Where-Object { $Tools -notcontains $_ })

if ($Action -eq 'Install') {
    Write-Host '[*] Installing the offline translation (replaced files are kept as *.ul_orig)...'
    foreach ($name in $Names) { try { Install-PatchFile $name } catch { Write-Failure $name $_ } }
    if ($Failed -eq 0) {
        foreach ($name in $Names) { try { Test-PatchFile $name } catch { Write-Failure $name $_ } }
    }
} else {
    Write-Host '[*] Restoring the original game files...'
    foreach ($name in $Names) { try { Restore-GameFile $name } catch { Write-Failure $name $_ } }
    if ($Failed -eq 0) { Remove-EmptyFolders }
}

Write-Host ''
if ($Failed -gt 0) {
    Write-Host "[ERROR] $Failed file(s) failed. Close the game, check the folder permissions and run this script again."
    exit 1
}
if ($Action -eq 'Install') {
    Write-Host '[SUCCESS] Patch installed successfully! 100% offline.'
    Write-Host '[INFO] You can now start the game normally.'
} else {
    Write-Host '[SUCCESS] Original game files restored. You can delete this patch folder now.'
}
exit 0
"""
