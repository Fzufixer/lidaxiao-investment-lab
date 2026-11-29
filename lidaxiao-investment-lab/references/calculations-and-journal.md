# 可执行测算与复盘

## 情景测算

在临时工作区写输入JSON；以下都是假设，币种由用户指定，所有金额保持同币种。

```json
{"equity":100000,"debt":50000,"cash":10000,"annual_borrow_rate":0.06,"months":12,"fee_rate_each_side":0.001,"shocks":[-0.1,-0.2,-0.3,-0.5]}
```

```bash
python <skill>/scripts/decision.py scenario --input /absolute/workspace/scenario.json
```

`equity`是自有净资产；总资产=equity+debt；投资资产=总资产−cash。期末净资产=cash+投资资产×(1+涨跌幅)−debt−单利利息−买入费−卖出费。费率为小数：0.001=0.1%。债务维持全期，现金无收益，买入费在期末统一扣除。计算忽略税费差异、分红、现金利息、强平、追加保证金、利率变化和路径依赖，不可用来算爆仓线。净资产不大于0时“回本涨幅”无定义。回本涨幅是净资产收益率，不是持仓价格反弹幅度；若借款和仓位保持不变，后者需以剩余投资资产为分母另算，并明确后续利息假设。

## 交易成本

```json
{"capital":100000,"cost_rate_each_side":0.001,"annual_one_way_turnover":20}
```

```bash
python <skill>/scripts/decision.py costs --input /absolute/workspace/costs.json
```

估算年成本=本金×单边换手倍数×2×单边综合成本率。单边换手20倍对应全年累计买入20倍本金且累计卖出20倍本金。必须注明费率包含了什么；不能把A股印花税机械设成双边征收。单边综合费率为双边平均假设，实际不对称费用应先折算。模型本金固定、不计复利、不是收益预测。

## 决策日志

日志路径必须在用户的持久工作区，不能放在技能目录。宿主存在Library时，先取已有日志最新版本到本地，修改后替换同一文件，保留版本；没有日志则新建。以下命令本身只负责本地文件，调用者负责持久保存。单写入者追加，勿并行写同一日志。

```json
{
  "thesis":"我的可检验判断",
  "counterevidence":"目前最强的相反证据",
  "invalidate_if":"出现什么具体情况就放弃或调整判断",
  "review_date":"2027-01-15",
  "book_citations":[{"pdf_page":37,"claim":"转述，核对原页后再填"}],
  "sources":[],
  "assumptions":[],
  "action":"观察/待核验/用户自行决定"
}
```

```bash
python <skill>/scripts/decision.py journal-add --journal /absolute/persistent/decisions.jsonl --input /absolute/workspace/entry.json
python <skill>/scripts/decision.py journal-list --journal /absolute/persistent/decisions.jsonl --due YYYY-MM-DD
```

`review_date`例子是占位示例；按用户时区与期限选择实际日期。`--due`列出截至指定日期未复盘的记录，不设置通知、不后台运行。

复盘输入：

```json
{"outcome":"事实结果与数据来源","process_error":"原判断的过程哪里错了或仍成立","next_action":"下一步及新判断的失效条件"}
```

```bash
python <skill>/scripts/decision.py journal-review --journal /absolute/persistent/decisions.jsonl --id RETURNED_ID --input /absolute/workspace/review.json
```

原始决策永不覆盖；复盘追加同ID的独立事件。若需再次跟踪，创建新决策并在输入中记录 `parent_decision_id`。历史记录、例子中的标的和收益均不代表推荐。
