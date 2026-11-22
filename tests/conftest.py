"""Cho phép `import src.xxx` khi chạy pytest từ thư mục gốc của repo."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))