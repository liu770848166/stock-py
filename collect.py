"""向后兼容的采集入口，推荐使用: python -m stock_script.cli 或 stock-collect"""

from stock_script.cli import run_collect

if __name__ == "__main__":
    run_collect()
