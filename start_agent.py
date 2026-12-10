#!/usr/bin/env python
"""
InternPilot AI - Autonomous LWD Cockpit Startup Launcher
"""
import os
import sys
import subprocess
import webbrowser
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")

def print_banner():
    print("=" * 75)
    print(" 🤖 INTERNPILOT AI - AUTONOMOUS INTERN LWD & PERFORMANCE COCKPIT")
    print("=" * 75)
    print(" Workspace Directory:", BASE_DIR)
    print(" Backend Directory:  ", BACKEND_DIR)
    print(" Dashboard URL:       http://127.0.0.1:8000/api/notifications/dashboard/")
    print("=" * 75)

def ensure_seeded():
    print("\n📦 Checking database initialization...")
    try:
        cmd = [sys.executable, "manage.py", "shell", "-c",
               "from interns.models import InternProfile; print(InternProfile.objects.count())"]
        res = subprocess.run(cmd, capture_output=True, text=True, cwd=BACKEND_DIR)
        count = int(res.stdout.strip() or "0")
        if count == 0:
            print("🌱 Seeding realistic intern cohort and AI milestone schedules...")
            subprocess.run([sys.executable, "seed_db.py"], check=False, cwd=BACKEND_DIR)
        else:
            print(f"✅ Database initialized with {count} active intern profile(s).")
    except Exception as e:
        print("⚠️ Database check warning:", e)

def open_browser():
    url = "http://127.0.0.1:8000/api/notifications/dashboard/"
    print(f"\n🌐 Opening Chrome browser to: {url}")
    try:
        # Attempt to open specifically in Chrome if available
        chrome_path = "C:/Program Files/Google/Chrome/Application/chrome.exe %s"
        if os.path.exists("C:/Program Files/Google/Chrome/Application/chrome.exe"):
            webbrowser.get(chrome_path).open(url)
        elif os.path.exists("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe"):
            webbrowser.get("C:/Program Files (x86)/Google/Chrome/Application/chrome.exe %s").open(url)
        else:
            webbrowser.open(url)
    except Exception:
        webbrowser.open(url)

def main():
    print_banner()

    if not os.path.exists(BACKEND_DIR):
        print("❌ Error: backend directory not found!")
        sys.exit(1)

    os.chdir(BACKEND_DIR)

    # Run Database Migrations
    print("\n📦 Applying Database Migrations...")
    subprocess.run([sys.executable, "manage.py", "migrate"], check=False)

    ensure_seeded()

    # If launched with auto flag or interactive
    if "--auto" in sys.argv or "-a" in sys.argv:
        open_browser()
        print("\n🚀 Starting InternPilot Cockpit Web Server at http://127.0.0.1:8000/ ...")
        subprocess.run([sys.executable, "manage.py", "runserver", "0.0.0.0:8000"])
        return

    print("\nSelect launch mode:")
    print(" [1] Start Web Cockpit Dashboard & Launch Chrome (Recommended)")
    print(" [2] Run Autonomous Agent Continuous Loop (Daemon)")
    print(" [3] Run Single Agent Cycle (--once)")
    print(" [4] Seed / Reset Demo Database Data")
    print(" [0] Exit")

    choice = input("\nEnter choice (0-4, default=1): ").strip()

    if choice == "2":
        print("\n🔄 Launching Continuous Autonomous Agent Daemon (Interval: 3600s)...")
        subprocess.run([sys.executable, "manage.py", "run_agent", "--interval", "3600"])
    elif choice == "3":
        print("\n🚀 Running Single Autonomous Agent Cycle...")
        subprocess.run([sys.executable, "manage.py", "run_agent", "--once"])
    elif choice == "4":
        print("\n🌱 Re-seeding database data...")
        subprocess.run([sys.executable, "seed_db.py"])
    elif choice == "0":
        print("Exiting.")
        sys.exit(0)
    else:
        open_browser()
        print("\n🌐 Starting Web Cockpit Server at http://127.0.0.1:8000/ ...")
        subprocess.run([sys.executable, "manage.py", "runserver", "0.0.0.0:8000"])

if __name__ == "__main__":
    main()
