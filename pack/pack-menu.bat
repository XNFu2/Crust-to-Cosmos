@echo off
chcp 65001 >nul
title Crust to Cosmos - Packwiz TUI
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0pack-tui.ps1"
