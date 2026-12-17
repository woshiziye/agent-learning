"""用当前解释器运行课堂验收，不联网。"""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    loop = ["labs/check_loop.py"]
    if "--mine" in sys.argv:
        loop.append("--mine")
    for args in (loop, ["-m", "unittest", "discover", "-s", "tests", "-v"]):
        subprocess.run([sys.executable] + args, cwd=root, check=True)
    print("本地回归通过。还需独立完成第 23 章迁移题并说明证据。")
