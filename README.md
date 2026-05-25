# auto-route-referral-pathfinder

患者转诊路径自动规划引擎 — 将医联体机构建模为加权有向图，在多维约束（距离、床位可得性、专科匹配度、医保覆盖）下自动计算最优转诊路径，LLM生成自然语言说明供医生参考。

## 场景故事（30秒demo）

> 患者在**市一医院**确诊需要转到心内科治疗。医生打开终端，输入：
> ```
> python main.py find-path -s hospital_001 -t 心内科 -k 3 --use-rich
> ```
> 系统瞬间返回3条最优路径：市一 → 省人民（市中心，床位紧张）、市一 → 区中心（较近，床位中等）、市一 → 社区心内科（最近，床位充足但专科能力有限）。
> 每条路径都附有LLM生成的通俗说明：「推荐路线经过市一医院→省人民医院，总距离12公里，预计转诊时间35分钟，该路线在专科匹配度上最优，但床位需要等待3天」。
> 医生结合患者病情和经济情况，选择了第二条路径，一键导出给医保办备案。

## 项目背景

在医联体建设中，转诊是实现分级诊疗的核心环节。然而，医生在实际操作中常常面临「不知道往哪转」的困境：

- 不清楚下级医院有哪些专科和床位资源
- 不知道转诊路径的距离和时间成本
- 不了解医保是否覆盖该转诊路径
- 需要手工比较多个转诊方案的优劣

本工具旨在帮助医生快速找到最优转诊路径，并提供清晰的决策参考。

## 核心功能

- **多约束路径搜索**：综合考虑距离、床位可得性、专科匹配度、医保覆盖等多维约束
- **图数据结构**：将医联体机构建模为加权有向图，支持多种查询
- **LLM路径说明**：自动生成「为什么选这条路径」的自然语言说明（支持 OpenAI / Anthropic）
- **CLI交互界面**：支持命令行查询、交互式模式、结果导出（json/text/markdown）
- **RESTful API**：提供Web接口，便于集成到现有系统
- **智能排名**：医保不兼容路径硬过滤，多维得分软排名

## 技术栈

| 组件 | 技术 | 说明 |
|------|------|------|
| 图算法 | NetworkX | 加权有向图构建与最短路径 |
| CLI | Rich | 彩色输出、表格、交互式选择 |
| Web服务 | FastAPI + Uvicorn | 高性能异步API |
| 数据验证 | Pydantic | 请求/响应模型校验 |
| LLM集成 | Anthropic / OpenAI SDK | 路径说明生成 |
| 代码质量 | Ruff + MyPy | Lint 和类型检查 |

## 目录结构

```
referral-pathfinder/
├── src/
│   ├── algorithms/    # 路径搜索算法（Dijkstra, A*, 多约束搜索）
│   ├── api/          # FastAPI Web服务（路由、中间件、schema）
│   ├── cli/          # 命令行工具（主入口、格式化、交互、导出）
│   ├── config/       # 配置加载（.env / config.json）
│   ├── engine/       # 推荐引擎整合
│   ├── graph/        # 图构建、查询、序列化
│   ├── llm/          # LLM说明生成器（API调用 + 模板fallback）
│   └── models/       # 数据模型（Hospital, Department, ReferralEdge）
├── data/
│   ├── mock_alliance_data.json   # 模拟医联体数据
│   ├── generate_mock_data.py     # 数据生成脚本
│   └── config.json.example       # 配置示例
├── tests/
│   ├── test_*.py     # 各模块单元测试
│   ├── test_api.py   # API集成测试
│   ├── test_cli.py   # CLI集成测试
│   └── benchmark.py  # 性能基准测试
├── main.py           # CLI入口（一键运行）
├── run_api.py        # API启动脚本
├── requirements.txt
├── pyproject.toml    # Ruff配置
├── .env.example      # 环境变量示例
└── README.md
```

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境变量

复制 `.env.example` 为 `.env`，填入API密钥：

```bash
cp .env.example .env
# 编辑 .env 填入以下变量之一：
# ANTHROPIC_API_KEY=sk-ant-...
# OPENAI_API_KEY=sk-...
```

**`.env.example` 环境变量说明：**

| 变量名 | 必填 | 说明 |
|--------|------|------|
| `ANTHROPIC_API_KEY` | 二选一 | Anthropic Claude API 密钥 |
| `OPENAI_API_KEY` | 二选一 | OpenAI API 密钥 |
| `API_PROVIDER` | 否 | `anthropic` 或 `openai`（默认：anthropic） |
| `MODEL_NAME` | 否 | 模型名称（默认：claude-sonnet-4-20250514） |
| `MOCK_DATA_FILE` | 否 | 模拟数据文件名（默认：mock_alliance_data.json） |
| `API_ENABLE_RATE_LIMIT` | 否 | `true`/`false`（默认：true） |
| `LOG_LEVEL` | 否 | 日志级别（默认：INFO） |
| `DEFAULT_WEIGHTS` | 否 | 默认权重JSON字符串 |

### CLI使用

#### 查看医院和科室

```bash
# 列出所有医院（支持 --use-rich 彩色输出）
python main.py list-hospitals
python main.py list-hospitals --use-rich
python main.py list-hospitals --output-format json

# 列出所有科室
python main.py list-departments

# 列出指定医院的科室
python main.py list-departments --hospital hospital_001

# 查看医院详细信息（含可转诊科室、床位情况）
python main.py hospital-info hospital_001
python main.py hospital-info hospital_001 --output-format json
```

#### 路径查询

```bash
# 基本路径查询（返回top-3最优路径）
python main.py find-path -s hospital_001 -t 心内科

# 指定返回路径数量
python main.py find-path -s hospital_001 -t 心内科 -k 5

# 自定义约束权重
python main.py find-path -s hospital_001 -t 心内科 --weights distance=0.5,bed_availability=0.3,specialty_match=0.2

# 输出格式（text / json / tree）
python main.py find-path -s hospital_001 -t 心内科 --output-format tree

# 彩色交互模式（可选择路径查看详细说明）
python main.py find-path -s hospital_001 -t 心内科 --use-rich
```

#### 交互式模式

```bash
# 启动交互式查询（引导式输入起点、目标科室、权重）
python main.py --interactive
```

#### 导出功能

```bash
# 导出为 Markdown（适合科室汇报）
python main.py export -s hospital_001 -t 心内科 -o result.md --format markdown

# 导出为 JSON（便于程序处理）
python main.py export -s hospital_001 -t 心内科 -o result.json --format json

# 导出为纯文本
python main.py export -s hospital_001 -t 心内科 -o result.txt --format text
```

### API服务

```bash
# 启动服务（方式一：一键启动）
python run_api.py

# 启动服务（方式二：使用uvicorn）
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# 访问 API 文档
open http://localhost:8000/docs
```

#### API端点

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/health` | 健康检查 |
| `GET` | `/hospitals` | 获取所有医院列表 |
| `GET` | `/hospitals/{hospital_id}` | 获取医院详情 |
| `GET` | `/departments?hospital_id=` | 获取医院科室列表 |
| `POST` | `/referral/optimize` | 优化转诊路径 |

#### API 请求/响应示例

**POST /referral/optimize**

请求体（JSON）：
```json
{
  "source_hospital_id": "hospital_001",
  "target_department": "心内科",
  "top_k": 3,
  "weights": {
    "distance": 0.3,
    "bed_availability": 0.4,
    "specialty_match": 0.2,
    "insurance": 0.1
  }
}
```

响应示例：
```json
{
  "source": "hospital_001",
  "target_department": "心内科",
  "paths": [
    {
      "path": ["hospital_001", "hospital_002", "hospital_003"],
      "total_distance": 12.5,
      "total_time": 35,
      "weighted_score": 0.85,
      "distance_score": 0.9,
      "bed_score": 0.7,
      "specialty_score": 0.95,
      "insurance_score": 1.0
    }
  ],
  "explanations": [
    "推荐路线经过市一医院→省人民医院→市心血管医院，总距离12.5公里，预计转诊时间35分钟。该路线在专科匹配度上最优（0.95），综合得分0.85。"
  ]
}
```

#### cURL 示例

```bash
# 健康检查
curl http://localhost:8000/health

# 获取医院列表
curl http://localhost:8000/hospitals

# 查询转诊路径
curl -X POST http://localhost:8000/referral/optimize \
  -H "Content-Type: application/json" \
  -d '{
    "source_hospital_id": "hospital_001",
    "target_department": "心内科",
    "top_k": 3
  }'
```

## 算法说明

### 多约束加权路径搜索

本工具使用改进的 Dijkstra 算法，综合考虑以下约束：

| 约束维度 | 键名 | 说明 |
|---------|------|------|
| 地理距离 | `distance` | 路径总距离（公里），越短越好 |
| 床位可得性 | `bed_availability` | 0-1 归一化分数，越高越好 |
| 专科匹配度 | `specialty_match` | 0-1 归一化分数，越高越好 |
| 医保覆盖 | `insurance` | 0/1 二值，1表示兼容 |

权重配置示例：`distance=0.3,bed_availability=0.4,specialty_match=0.2,insurance=0.1`

**搜索策略**：
1. **硬过滤**：医保不兼容路径直接排除（除非使用 `--no-insurance-filter`）
2. **多约束加权**：各维度归一化后加权求和，计算综合得分
3. **Top-K 返回**：返回得分最高的 K 条路径（默认 K=3）

**算法流程**：Dijkstra 单约束搜索 → A* 启发式优化 → 多约束加权排名 → LLM 说明生成

### LLM 说明生成

当配置了 API 密钥后，系统会调用 LLM 生成路径说明；未配置时使用模板填充作为降级方案。

**模板格式**（无 API key 时）：
> 推荐路线经过 {A→B→C}，总距离 {距离} 公里，预计耗时 {时间} 分钟，该路线 {优势描述}

## 开发

```bash
# 运行所有测试
pytest tests/ -v

# 运行带覆盖率测试
pytest tests/ --cov=src --cov-report=term-missing

# 代码检查
ruff check src/ --fix
mypy src/

# 性能基准测试
python -m tests.benchmark
```

## 常见问题

**Q: 启动报错 "FileNotFoundError: data/mock_alliance_data.json"**
确保在 `referral-pathfinder/` 目录下运行，或通过 `--data-path` 指定数据路径。

**Q: LLM 说明为空**
检查 `.env` 中是否配置了 `ANTHROPIC_API_KEY` 或 `OPENAI_API_KEY`。未配置时使用模板填充。

**Q: 路径查询返回空结果**
可能原因：(1) 起点医院不存在，(2) 没有到目标科室的转诊路径，(3) 所有路径都被医保过滤（尝试 `--no-insurance-filter`）。

**Q: 交互模式无法选择路径**
确保终端支持 ANSI 颜色输出，Windows 下建议使用 PowerShell 或 WSL。

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
