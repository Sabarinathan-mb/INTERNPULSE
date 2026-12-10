@echo off
TITLE InternPilot AI - Autonomous LWD Cockpit Launcher
echo =======================================================
echo  🤖 Starting InternPilot AI Cockpit & Launching Chrome
echo =======================================================
cd /d "%~dp0"
python start_agent.py --auto
pause
