import sys
import subprocess
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]

def main():
    py_exec = sys.executable
    print("Launching Uvicorn server...")
    proc = subprocess.Popen(
        [py_exec, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BASE_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    try:
        # Give server 2 seconds to bind port
        time.sleep(2)

        # Run verification script
        print("Running live verification tests...")
        verify_proc = subprocess.run(
            [py_exec, str(BASE_DIR / "backend" / "tests" / "verify_live.py")],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True
        )

        print("--- VERIFICATION OUTPUT ---")
        print(verify_proc.stdout)
        if verify_proc.stderr:
            print("--- STDERR ---")
            print(verify_proc.stderr)

        if verify_proc.returncode != 0:
            print("Verification failed!")
            sys.exit(verify_proc.returncode)
        else:
            print("Verification succeeded!")

    finally:
        print("Terminating Uvicorn server...")
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
        print("Server shutdown completed.")

if __name__ == "__main__":
    main()
