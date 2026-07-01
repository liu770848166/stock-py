# stock-script

股票数据采集与 AI 分析工具。

## 项目结构

```
stock-script/
├── src/stock_script/       # 主代码包
│   ├── collectors/         # 数据采集模块
│   ├── analyzers/          # AI 分析模块
│   ├── utils/              # 工具函数
│   ├── config.py           # 配置加载
│   └── cli.py              # 命令行入口
├── scripts/                # 可执行脚本
├── tests/                  # 单元测试
├── config/                 # 配置文件示例
├── logs/                   # 日志输出
├── models/                 # 训练模型存储
├── data/                   # 本地数据缓存
├── requirements.txt
└── pyproject.toml
```

## 快速开始

```bash
# 1. 创建并激活虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 2. 安装依赖（可编辑模式）
pip install -e ".[dev]"

# 3. 配置环境变量
cp .env.example .env
# 编辑 .env 填入数据库和 API 配置

# 4. 运行
python collect.py                  # 数据采集
python analyzer.py 000001.SZ       # AI 分析
# 或使用命令行工具
stock-collect
stock-analyze 000001.SZ
```

## 开发

```bash
pytest
```
