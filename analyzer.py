"""向后兼容的分析入口，推荐使用: stock-analyze"""

import sys

from stock_script.cli import run_analyze

if __name__ == "__main__":
    stock_code = sys.argv[1] if len(sys.argv) > 1 else "000001.SZ"
    run_analyze(stock_code)
