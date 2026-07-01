import time
from datetime import datetime, timedelta
from typing import Dict, List

import mysql.connector
import pandas as pd

from stock_script.config import LOGS_DIR, get_tushare_token
from stock_script.utils.logger import setup_logger


class StockDataCollector:
    def __init__(self, db_config: Dict):
        """初始化数据采集器"""
        self.db_config = db_config
        self.db_connection = None
        self.logger = setup_logger(
            "StockDataCollector",
            LOGS_DIR / "stock_collector.log",
        )

        self.api_endpoints = {
            "tushare": "https://api.tushare.pro",
            "eastmoney": "http://push2.eastmoney.com/api/qt",
            "sina": "https://hq.sinajs.cn",
        }

    def connect_database(self):
        """连接MySQL数据库"""
        try:
            self.db_connection = mysql.connector.connect(**self.db_config)
            self.logger.info("数据库连接成功")
            return True
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            return False

    def is_trading_day(self, date: datetime) -> bool:
        """检查是否为交易日"""
        breakpoint()
        query = """
        SELECT is_trading_day FROM trading_calendar
        WHERE trade_date = %s
        """
        try:
            cursor = self.db_connection.cursor()
            print("111", (date.strftime("%Y-%m-%d"),))
            cursor.execute(query, (date.strftime("%Y-%m-%d"),))
            result = cursor.fetchone()
            cursor.close()

            if result and result[0] == 1:
                return True
            return False

        except Exception as e:
            self.logger.error(f"检查交易日失败: {e}")
            return False

    def get_stock_list(self) -> List[Dict]:
        """获取股票列表"""
        try:
            self.logger.info("获取股票列表...")

            query = "SELECT stock_code, stock_name, market FROM stock_info WHERE is_active = 1"
            cursor = self.db_connection.cursor(dictionary=True)
            cursor.execute(query)
            stock_list = cursor.fetchall()
            cursor.close()

            self.logger.info(f"获取到 {len(stock_list)} 只活跃股票")
            return stock_list

        except Exception as e:
            self.logger.error(f"获取股票列表失败: {e}")
            return []

    def fetch_stock_data(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """从API获取股票数据"""
        try:
            data = self._fetch_from_tushare(stock_code, start_date, end_date)

            if data is None or len(data) == 0:
                data = self._fetch_from_eastmoney(stock_code, start_date, end_date)

            if data is None or len(data) == 0:
                data = self._fetch_from_sina(stock_code, start_date, end_date)

            return data

        except Exception as e:
            self.logger.error(f"获取股票 {stock_code} 数据失败: {e}")
            return pd.DataFrame()

    def _fetch_from_tushare(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """从Tushare API获取数据"""
        try:
            import tushare as ts

            token = get_tushare_token()
            if not token:
                self.logger.warning("未配置 TUSHARE_TOKEN，跳过 Tushare 数据源")
                return pd.DataFrame()

            ts.set_token(token)
            pro = ts.pro_api()

            df = pro.daily(ts_code=stock_code, start_date=start_date, end_date=end_date)

            if len(df) > 0:
                df = df[["trade_date", "open", "high", "low", "close", "vol", "amount"]]
                df.columns = [
                    "trade_date",
                    "open_price",
                    "high_price",
                    "low_price",
                    "close_price",
                    "volume",
                    "amount",
                ]
                df["trade_date"] = pd.to_datetime(df["trade_date"])

                self.logger.info(f"从Tushare获取到 {stock_code} 的 {len(df)} 条数据")
                return df

            return pd.DataFrame()

        except Exception as e:
            self.logger.warning(f"Tushare API调用失败: {e}")
            return pd.DataFrame()

    def _fetch_from_eastmoney(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """从东方财富API获取数据"""
        try:
            self.logger.info(f"尝试从东方财富获取 {stock_code} 数据")
            return pd.DataFrame()

        except Exception as e:
            self.logger.warning(f"东方财富API调用失败: {e}")
            return pd.DataFrame()

    def _fetch_from_sina(self, stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
        """从新浪财经API获取数据"""
        try:
            self.logger.info(f"尝试从新浪财经获取 {stock_code} 数据")
            return pd.DataFrame()

        except Exception as e:
            self.logger.warning(f"新浪财经API调用失败: {e}")
            return pd.DataFrame()

    def save_stock_data(self, data: pd.DataFrame, stock_code: str):
        """保存股票数据到数据库"""
        if len(data) == 0:
            self.logger.warning(f"股票 {stock_code} 没有数据需要保存")
            return

        try:
            cursor = self.db_connection.cursor()

            save_query = """
            REPLACE INTO stock_daily_data
            (stock_code, trade_date, open_price, high_price, low_price,
             close_price, volume, amount, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW())
            """

            records = []
            for _, row in data.iterrows():
                records.append(
                    (
                        stock_code,
                        row["trade_date"].strftime("%Y-%m-%d"),
                        float(row["open_price"]),
                        float(row["high_price"]),
                        float(row["low_price"]),
                        float(row["close_price"]),
                        int(row["volume"]),
                        float(row["amount"]),
                    )
                )

            cursor.executemany(save_query, records)
            self.db_connection.commit()
            cursor.close()

            self.logger.info(f"成功保存 {stock_code} 的 {len(records)} 条数据")

        except Exception as e:
            self.db_connection.rollback()
            self.logger.error(f"保存股票数据失败: {e}")

    def collect_daily_data(self):
        """每日数据采集主函数"""
        try:
            today = datetime.now()
            if not self.is_trading_day(today):
                self.logger.info(f"{today.strftime('%Y-%m-%d')} 不是交易日，跳过数据采集")
                return

            if not self.connect_database():
                return

            stock_list = self.get_stock_list()
            if not stock_list:
                self.logger.error("没有获取到股票列表")
                return

            end_date = today.strftime("%Y%m%d")
            start_date = (today - timedelta(days=30)).strftime("%Y%m%d")

            success_count = 0
            fail_count = 0

            for stock in stock_list:
                stock_code = stock["stock_code"]

                try:
                    data = self.fetch_stock_data(stock_code, start_date, end_date)

                    if len(data) > 0:
                        self.save_stock_data(data, stock_code)
                        success_count += 1
                    else:
                        fail_count += 1
                        self.logger.warning(f"股票 {stock_code} 没有获取到数据")

                    time.sleep(0.1)

                except Exception as e:
                    fail_count += 1
                    self.logger.error(f"处理股票 {stock_code} 时发生错误: {e}")

            self.logger.info(f"数据采集完成: 成功 {success_count} 只，失败 {fail_count} 只")

        except Exception as e:
            self.logger.error(f"每日数据采集发生错误: {e}")
        finally:
            if self.db_connection:
                self.db_connection.close()
                self.logger.info("数据库连接已关闭")
