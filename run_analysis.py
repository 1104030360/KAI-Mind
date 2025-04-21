"""
KAI Mind Application Launcher

This script provides an enhanced startup experience compared to directly running Analysis.py:
- Automatic browser opening for better UX
- Health check mechanism to ensure Flask is ready
- Startup time monitoring
- PyInstaller support for .exe packaging
- Optional initialization request to the server

Usage:
    python run_analysis.py

The script will:
1. Start the Flask server (Analysis.py)
2. Wait for the server to be ready (up to 2 minutes)
3. Automatically open the browser to http://127.0.0.1:5000
4. Display startup time metrics
"""

import subprocess
import sys
import os
import time
import webbrowser
import requests


def get_script_path(filename):
    """
    Get the absolute path to a script file, supporting PyInstaller packaging.

    When running from source: Uses current directory
    When running as .exe: Uses PyInstaller's temporary folder (_MEIPASS)

    Args:
        filename (str): Name of the script file (e.g., 'Analysis.py')

    Returns:
        str: Absolute path to the script file
    """
    if getattr(sys, 'frozen', False):
        # Running as compiled executable
        base_path = sys._MEIPASS
    else:
        # Running from source
        base_path = os.path.abspath(".")
    return os.path.join(base_path, filename)


def start_analysis_server():
    """
    Start the Flask server and wait for it to be ready.

    This function:
    1. Spawns a subprocess to run Analysis.py
    2. Polls the /ping endpoint to check server readiness
    3. Times the startup process
    4. Returns when server responds or times out after 2 minutes

    Returns:
        tuple: (process, startup_time) if successful
        None: if server failed to start within timeout
    """
    print("🚀 Starting Analysis.py Flask server (熱重載模式)...")
    print("   📝 Python 檔案修改後會自動重啟")
    print("   🌐 前端 JS/CSS 修改後請強制刷新瀏覽器 (Cmd+Shift+R)")
    t_start = time.time()

    python_exe = sys.executable
    script_path = get_script_path("Analysis.py")

    # Start Flask server in subprocess
    process = subprocess.Popen([python_exe, script_path])

    # Wait for Flask to be ready (max 2 minutes)
    max_attempts = 240
    for attempt in range(max_attempts):
        try:
            res = requests.get("http://127.0.0.1:3333/ping", timeout=1)
            if res.status_code == 200:
                t_ready = time.time()
                startup_time = t_ready - t_start
                print(f"✅ Flask server is up! 啟動耗時: {startup_time:.2f} 秒")
                return process, startup_time
        except requests.exceptions.RequestException:
            # Server not ready yet, wait and retry
            time.sleep(0.5)

    # Phase 12 Emergent Fix: Properly terminate subprocess on timeout
    # Timeout: server didn't start in time - MUST cleanup subprocess
    print("❌ Flask server did not start within 2 minutes.")
    print("   Please check for errors in the console output above.")
    print("   ⏹️  Terminating orphaned subprocess...")

    try:
        # Try graceful termination first
        process.terminate()
        try:
            process.wait(timeout=5)  # Wait 5 seconds for graceful shutdown
            print("   ✅ Subprocess terminated gracefully")
        except subprocess.TimeoutExpired:
            # Force kill if graceful termination failed
            print("   ⚠️  Graceful termination failed, forcing kill...")
            process.kill()
            process.wait()
            print("   ✅ Subprocess killed")
    except Exception as e:
        print(f"   ⚠️  Error during subprocess cleanup: {e}")

    return None


def send_initialization_request():
    """
    Send an optional initialization POST request to the server.

    Note: The /perform-action endpoint currently only logs the request
    and doesn't perform any actual initialization. This function is
    kept for backward compatibility but can be removed if not needed.

    Returns:
        bool: True if request succeeded, False otherwise
    """
    data = {"action": "start"}
    try:
        response = requests.post(
            "http://127.0.0.1:3333/api/v2/perform-action",  # Updated to use blueprint route
            json=data,
            timeout=5
        )
        if response.status_code == 200:
            print("📨 Initialization request sent successfully")
            return True
        else:
            print(
                f"⚠️ Server responded with status code: {
                    response.status_code}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Error sending initialization request: {e}")
        return False


def open_browser(url="http://127.0.0.1:3333"):
    """
    Open the application URL in the default web browser.

    Args:
        url (str): The URL to open (default: http://127.0.0.1:3333)
    """
    print(f"🌐 Opening browser at {url}")
    try:
        webbrowser.open(url)
    except Exception as e:
        print(f"⚠️ Could not open browser automatically: {e}")
        print(f"   Please manually navigate to {url}")


def main():
    """
    Main entry point for the launcher.

    Orchestrates the startup sequence:
    1. Start Flask server
    2. Wait for health check
    3. Open browser
    4. Send initialization request (optional)
    5. Report total startup time
    """
    print("=" * 60)
    print("  KAI Mind - Launcher")
    print("=" * 60)

    total_start = time.time()

    # Step 1: Start Flask server
    result = start_analysis_server()
    if not result:
        print("\n❌ Failed to start the server. Exiting.")
        sys.exit(1)

    process, launch_time = result

    # Step 2: Open browser
    open_browser()

    # Step 3: Send initialization request (optional, can be removed)
    send_initialization_request()

    # Step 4: Report total time
    total_time = time.time() - total_start
    print("\n" + "=" * 60)
    print(f"✅ 應用程式啟動完成！總耗時: {total_time:.2f} 秒")
    print(f"   Flask 啟動: {launch_time:.2f} 秒")
    print(f"   其他初始化: {total_time - launch_time:.2f} 秒")
    print("=" * 60)
    print("\n📌 提示:")
    print("   - 應用程式現在正在背景運行")
    print("   - 請勿關閉此命令列視窗")
    print("   - 按 Ctrl+C 可停止伺服器")
    print("\n")

    # Keep the process running
    try:
        process.wait()
    except KeyboardInterrupt:
        print("\n\n⏹️  正在停止伺服器...")
        process.terminate()
        process.wait()
        print("✅ 伺服器已停止")


if __name__ == "__main__":
    main()
