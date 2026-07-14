"""
Echo — single-command launcher.
Usage:  python run.py [--cli | --server | --task "your goal"]
"""
import argparse, sys, os
from dotenv import load_dotenv

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass

load_dotenv()

def main():
    parser = argparse.ArgumentParser(description="Echo AI Companion")
    parser.add_argument("--cli",    action="store_true", help="Run in terminal mode")
    parser.add_argument("--server", action="store_true", help="Run dashboard server (default)")
    parser.add_argument("--task",   type=str,            help="Run a single task and exit")
    parser.add_argument("--port",   type=int, default=int(os.getenv("ECHO_DASHBOARD_PORT", 8765)))
    args = parser.parse_args()
    
    print("🌌 Echo starting up...")
    
    if args.task:
        from echo.agent.loop import smart_agent
        smart_agent(args.task)
    elif args.cli:
        from echo.agent.loop import smart_agent
        print("Echo CLI ready. Type a goal, or 'quit'.\n")
        while True:
            try:
                goal = input("🎯 > ").strip()
                if goal in ("quit", "exit"): break
                if goal:
                    trace = smart_agent(goal)
                    if trace:
                        last_action = trace[-1]
                        if last_action.get("tool") == "chat" and last_action.get("success"):
                            print(f"\n🤖: {last_action.get('result')}\n")
            except KeyboardInterrupt:
                break
    else:
        # Default: server
        import echo.config as config
        config.is_server_mode = True
        
        import uvicorn, webbrowser, threading
        from echo.server.app import app
        
        url = f"http://localhost:{args.port}"
        print(f"📡 Dashboard: {url}")
        
        # Auto-open browser after 1.5s (gives server time to start)
        def open_browser():
            import time
            time.sleep(1.5)
            webbrowser.open(url)
        
        threading.Thread(target=open_browser, daemon=True).start()
        
        uvicorn.run(app, host="0.0.0.0", port=args.port)

if __name__ == "__main__":
    main()