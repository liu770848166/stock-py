"""命令行入口。"""

from stock_script.analyzers import AIStockAnalyzer
from stock_script.collectors import StockDataCollector
from stock_script.config import get_db_config


def run_collect() -> None:
    """执行每日数据采集。"""
    collector = StockDataCollector(get_db_config())
    collector.collect_daily_data()


def run_analyze(stock_code: str = "000001.SZ") -> None:
    """训练并预测指定股票趋势。"""
    analyzer = AIStockAnalyzer(get_db_config())
    if not analyzer.connect_database():
        return

    try:
        analyzer.train_trend_model(stock_code)
        analyzer.predict_trend(stock_code)
    finally:
        if analyzer.db_connection:
            analyzer.db_connection.close()


if __name__ == "__main__":
    run_collect()
