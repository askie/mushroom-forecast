# 网页端公开预报查询参考（Web Agent）

适用于无手机配对、只需要公开地区/城市出菇指数与预报摘要的场景。无需账号或 token，直接访问 Mushroom Forecast 公开网站。

## 站点入口

- **统一公网域名（默认）**：`https://mushroom-forecast.com`（覆盖美国 `/us/`、欧洲 `/eu/`、中国 `/cn/` 等 51 个国家和地区）
- 使用 `--market cn` 时，脚本会自动为路径补全 `/cn/` 前缀（例如 `page /yunnan/dali/` 会自动请求 `/cn/yunnan/dali/`）。
- 可通过环境变量 `MUSHROOM_WEB_BASE_URL` 或 `--base-url` 覆盖默认域名。

## 核心命令（`scripts/web_agent.py`）

只需 Python 3 标准库，输出统一为 JSON：

### 1. 读取站点总览（`llms.txt`）

```bash
python3 scripts/web_agent.py llms
python3 scripts/web_agent.py --market cn llms
```

用于快速了解当前开放的国家、目录结构与数据说明。

### 2. 搜索地区与城市页面（`sitemap`）

```bash
# 搜索美国俄勒冈州或波特兰的预报页
python3 scripts/web_agent.py sitemap --query portland --limit 10

# 搜索欧洲站点
python3 scripts/web_agent.py sitemap --path /eu/sitemap.xml --query bayern --limit 10

# 搜索中国站
python3 scripts/web_agent.py --market cn sitemap --query yunnan --limit 10
```

返回匹配的页面 URL 列表（`urls`）。

### 3. 提取页面结构化预报（`page`）

```bash
python3 scripts/web_agent.py page /us/oregon/portland/
python3 scripts/web_agent.py --market cn page /yunnan/kunming/
```

自动提取并返回：
- `title`：页面标题
- `description`：页面摘要描述
- `headings`：核心章节标题
- `jsonLd`：页面内嵌的 JSON-LD 结构化数据（包含 Dataset / 地区指数信息）
- `excerpt`：清洗后的正文文本摘要（默认截断至 2000 字符，避免上下文过长）

## 边界与注意事项

1. 网页端数据为公开地区/城市级出菇指数概览，不包含用户私人收藏、手机定位或具体林块（patch）级地图交互。
2. 当用户需要“在我手机地图上打开”“按我当前位置找具体林块”“发起导航或收藏”时，应切换到 APP 端技能（见 `references/app-api.md`）。
3. 公开网页若返回 `503`，表示该地区当日快照正在生成，可稍后重试；返回 `404` 表示该路径不存在，请先用 `sitemap` 确认规范路径。
4. 指数与回升日期仅为环境模型参考，不可用于蘑菇种类鉴定或判断可食用性。
