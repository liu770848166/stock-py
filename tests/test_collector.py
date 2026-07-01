from stock_script import __version__
from stock_script.collectors import StockDataCollector


def test_version():
    assert __version__ == "0.1.0"


def test_collector_init(db_config):
    collector = StockDataCollector(db_config)
    assert collector.db_config == db_config
    assert collector.db_connection is None
