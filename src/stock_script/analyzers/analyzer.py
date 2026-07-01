import os
from datetime import datetime
from typing import Dict, List, Optional

import joblib
import mysql.connector
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler

from stock_script.config import LOGS_DIR, MODELS_DIR
from stock_script.utils.logger import setup_logger


class AIStockAnalyzer:
    def __init__(self, db_config: Dict):
        """初始化AI分析器"""
        self.db_config = db_config
        self.db_connection = None
        self.logger = setup_logger(
            "AIStockAnalyzer",
            LOGS_DIR / "ai_analyzer.log",
        )

        self.trend_model = None
        self.sentiment_model = None
        self.scaler = StandardScaler()

        self.model_dir = str(MODELS_DIR)
        os.makedirs(self.model_dir, exist_ok=True)

    def connect_database(self):
        """连接数据库"""
        try:
            self.db_connection = mysql.connector.connect(**self.db_config)
            self.logger.info("数据库连接成功")
            return True
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            return False

    def get_stock_analysis_data(self, stock_code: str, days: int = 120) -> pd.DataFrame:
        """获取股票分析数据"""
        try:
            query = """
            SELECT d.trade_date, d.open_price, d.high_price, d.low_price, d.close_price,
                   d.volume, d.amount, d.turnover_rate,
                   i.ma5, i.ma10, i.ma20, i.ma60,
                   i.macd, i.macd_signal, i.macd_hist,
                   i.rsi6, i.rsi12, i.rsi24,
                   i.kdj_k, i.kdj_d, i.kdj_j,
                   i.boll_upper, i.boll_middle, i.boll_lower,
                   i.volume_ratio
            FROM stock_daily_data d
            LEFT JOIN stock_indicators i ON d.stock_code = i.stock_code AND d.trade_date = i.trade_date
            WHERE d.stock_code = %s
            ORDER BY d.trade_date DESC
            LIMIT %s
            """

            cursor = self.db_connection.cursor(dictionary=True)
            cursor.execute(query, (stock_code, days))
            data = cursor.fetchall()
            cursor.close()

            if data:
                df = pd.DataFrame(data)
                df["trade_date"] = pd.to_datetime(df["trade_date"])
                df = df.sort_values("trade_date").reset_index(drop=True)
                return df

            return pd.DataFrame()

        except Exception as e:
            self.logger.error(f"获取股票 {stock_code} 分析数据失败: {e}")
            return pd.DataFrame()

    def prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """准备特征数据"""
        try:
            df["return_1d"] = df["close_price"].pct_change(1)
            df["return_3d"] = df["close_price"].pct_change(3)
            df["return_5d"] = df["close_price"].pct_change(5)
            df["return_10d"] = df["close_price"].pct_change(10)

            df["volatility_5d"] = df["return_1d"].rolling(window=5).std()
            df["volatility_10d"] = df["return_1d"].rolling(window=10).std()

            df["price_position_20d"] = (df["close_price"] - df["low_price"].rolling(20).min()) / (
                df["high_price"].rolling(20).max() - df["low_price"].rolling(20).min()
            )

            df["macd_cross"] = np.where(df["macd"] > df["macd_signal"], 1, 0)
            df["rsi_overbought"] = np.where(df["rsi12"] > 70, 1, 0)
            df["rsi_oversold"] = np.where(df["rsi12"] < 30, 1, 0)
            df["kdj_golden_cross"] = np.where(
                (df["kdj_k"] > df["kdj_d"]) & (df["kdj_k"].shift(1) <= df["kdj_d"].shift(1)),
                1,
                0,
            )

            feature_columns = [
                "return_1d",
                "return_3d",
                "return_5d",
                "return_10d",
                "volatility_5d",
                "volatility_10d",
                "price_position_20d",
                "ma5",
                "ma10",
                "ma20",
                "ma60",
                "macd",
                "macd_signal",
                "macd_hist",
                "rsi6",
                "rsi12",
                "rsi24",
                "kdj_k",
                "kdj_d",
                "kdj_j",
                "boll_upper",
                "boll_middle",
                "boll_lower",
                "volume_ratio",
                "macd_cross",
                "rsi_overbought",
                "rsi_oversold",
                "kdj_golden_cross",
            ]

            features = df[feature_columns].fillna(0)
            return features.values

        except Exception as e:
            self.logger.error(f"准备特征数据失败: {e}")
            return np.array([])

    def train_trend_model(self, stock_code: str) -> bool:
        """训练趋势预测模型"""
        try:
            df = self.get_stock_analysis_data(stock_code, days=500)
            if len(df) < 100:
                self.logger.warning(f"股票 {stock_code} 数据不足，无法训练模型")
                return False

            features = self.prepare_features(df)
            if len(features) == 0:
                return False

            df["future_return_5d"] = df["close_price"].shift(-5) / df["close_price"] - 1
            df["label"] = np.where(
                df["future_return_5d"] > 0.02,
                1,
                np.where(df["future_return_5d"] < -0.02, 0, -1),
            )

            valid_mask = df["label"] != -1
            X = features[valid_mask]
            y = df.loc[valid_mask, "label"].values

            if len(X) < 50:
                self.logger.warning(f"股票 {stock_code} 有效样本不足，无法训练模型")
                return False

            X_scaled = self.scaler.fit_transform(X)
            self.trend_model = RandomForestClassifier(n_estimators=100, random_state=42)
            self.trend_model.fit(X_scaled, y)

            model_path = os.path.join(self.model_dir, f"{stock_code}_trend_model.joblib")
            joblib.dump(
                {"model": self.trend_model, "scaler": self.scaler},
                model_path,
            )
            self.logger.info(f"股票 {stock_code} 趋势模型训练完成，已保存至 {model_path}")
            return True

        except Exception as e:
            self.logger.error(f"训练股票 {stock_code} 趋势模型失败: {e}")
            return False

    def predict_trend(self, stock_code: str) -> Optional[int]:
        """预测股票短期趋势"""
        try:
            model_path = os.path.join(self.model_dir, f"{stock_code}_trend_model.joblib")
            if not os.path.exists(model_path):
                self.logger.warning(f"股票 {stock_code} 模型不存在，请先训练")
                return None

            saved = joblib.load(model_path)
            self.trend_model = saved["model"]
            self.scaler = saved["scaler"]

            df = self.get_stock_analysis_data(stock_code, days=120)
            if df.empty:
                return None

            features = self.prepare_features(df)
            if len(features) == 0:
                return None

            latest = self.scaler.transform(features[-1:])
            prediction = self.trend_model.predict(latest)[0]
            self.logger.info(f"股票 {stock_code} 趋势预测结果: {prediction}")
            return int(prediction)

        except Exception as e:
            self.logger.error(f"预测股票 {stock_code} 趋势失败: {e}")
            return None
