# 数据及复算说明

在本目录运行 Python 3.12、pandas 2.2.3、NumPy。依次运行下列命令。原始快照随包保存，计算无需联网。SHA256SUMS 固定本次输入。输出均为美元、简单收益的小数或交易日。CAGR 用 252 个交易日年化。未换算购买力，也没有扣个人所得税。

```sh
python checks.py
python research.py
python compare.py
python stress.py
python diagnostics.py
python weights.py
python holdout.py
```

- data/{qqq,spy,schd,tqqq}.csv 来自 https://github.com/jinhoOps/stock-snowball/tree/main/src/data/indices 。close 按拆股一致口径使用，dividend 作为每股分配在记录日再投资，总收益为 (close+dividend)/prior_close−1。信号只用 close。TQQQ 主收益另取 Tiingo 快照。
- data/{vt,ewh,ewj}.csv 与 vt_source.py 来自 https://github.com/kacaw/TAIEXtoVT 。value 已含 Yahoo adjclose 调整，不能再次加息。EWJ、EWH 是美元计价的日本、香港股票 ETF。不能代替中国内地指数。
- data/{sgov,etf-qld,etf-tqqq,index-nq}.csv 来自 https://github.com/ravelab/l-etf/tree/main/data 。sgov 原文件名 risk-sgov.csv。实际基金只用基金成立后相邻两日 adj_close 收益。index-nq 仅取标记 QQQ 的 adj_close 做交叉检验，open/close 混合了指数口径。未使用拼接水平跨段计算日收益。TB3MS 段为月度 adj_close，source=fred+er；其值不是可直接除以 100 的利率。文件不足以证明过去逐月的计息与发布时间。
- rates.csv 实为 FRED 返回的 ZIP，其中 DFF 与 DTB3 在两个 CSV。使用前两个美股交易日所知数值，按两次收盘间实际天数/360 计息。DTB3 是贴现报价；这里近似持有收益，忽略票据价格波动及贴现到等价收益率的换算。联储历史文件不是逐日发布时点快照。[FRED](https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF,DTB3)
- developed.zip 取发达市场因子 Mkt-RF+RF；usstyle.zip 取六组合中市值加权 BIG HiBM。通过累计价值跨美股休市日对齐。它们分别缺少新兴市场、小盘覆盖或股息可持续性筛选，指数形成方法、实施费和基金税负也不同。不能视作 VT、SCHD 的真正前身。历史因子文件有事后修订。[发达市场](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Developed_5_Factors_Daily_CSV.zip) · [美国风格](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/6_Portfolios_2x3_daily_CSV.zip)
- nasdaq-*.json 为 Nasdaq 历史成交日线接口，查询参数 assetclass=etf、fromdate=2010-02-01、todate=2025-12-31、limit=5000。例见 [TQQQ](https://api.nasdaq.com/api/quote/TQQQ/historical?assetclass=etf&fromdate=2010-02-01&todate=2025-12-31&limit=5000)。实际返回从 2016-11-30 起，SGOV 从 2020-05-28 起。用同日 open/close 比例拆分总收益，分红归入隔夜段；中间成交取两价几何平均作敏感性假设。它不代表实际 VWAP。

## 输出字典

daily 是逐日 B 决策、成交后状态及含费用收益；events 是 1999-04 起首个 20 年 70 档窗口的实际模型事件（仅列换仓、入金或转移）。previous_weight 为上个收盘权重；gross_transfer 为卖出美元额。两表按日期联接可追查订单。第一个定投日直接进入当时状态，不补扣以前的切换成本。B_grid 中 RSI、trend、joint 的 n/h 列沿用基准标签，实际定义见 signal 函数。windows 每行一个起点与政策，first 仅对已修剪者有值。mature 是自然首次修剪后月末数据，cycles 包含右删失。target_starts 是人工起点。pretrim 给首次触发前 B 回撤，one_year_weights 给初始权重无资金流实验。alternatives 为投资工具和资金规则的单因素变化，非候选资产的统一 stress 列无经济含义，勿用于被动基准或短债保护组合。stress_matrix 是独立损失假设。scenarios 是每条路径的结果。forward 是扩窗测试。execution 为实际 ETF 重叠期的日线执行代理。foreign 是跨市场机制反例。hysteresis 是再入阈值和借款价差测试。
