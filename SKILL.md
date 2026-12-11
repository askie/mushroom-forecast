---
name: mushroom-forecast
display_name: "蘑菇地图（出菇预报与手机联动）"
display_name_en: "Mushroom Forecast"
version: "1.0.0"
author: "Mushroom Forecast"
description: "Mushroom Forecast（蘑菇地图）统一 Agent 技能：支持公开网页端地区/城市出菇指数查询，以及通过局域网或 VPN（如 Tailscale）控制用户手机上的蘑菇地图 APP 进行林块规划、地图定位、热区查看、收藏与导航。适用于采蘑菇时间与地点规划、出菇预报查询及手机端联动操作。"
description_zh: "查询全球 51 个国家及中国各省市每日野生菌出菇指数，并支持通过局域网或 Tailscale 联动控制手机上的蘑菇地图 APP 进行林块筛选、地图定位、收藏与导航。"
description_en: "Query daily wild mushroom fruiting forecasts across 51 countries and control the Mushroom Forecast mobile app over LAN or Tailscale VPN for patch planning, map focus, favorites, and navigation."
license: MIT
examples_zh:
  - "今天云南哪里适合采蘑菇？"
  - "帮我查一下大理周边的出菇指数"
  - "帮我在手机蘑菇地图上找一块今天最适合去的林地并定位过去"
examples_en:
  - "Check today's mushroom forecast around Portland, Oregon"
  - "Where are the best mushroom foraging hotspots in Bavaria today?"
  - "Find the top forest patch near me and focus it on my mobile app map"
---

# Mushroom Forecast（蘑菇地图）Agent 技能

本技能整合了 **网页端公开预报查询** 与 **手机 APP 端内网联动控制** 两套能力。所有脚本仅依赖 Python 3 标准库，路径均相对本技能目录。

## 能力分工与路由规则

1. **网页端（公开查询，无需手机配对）**
   - 适用场景：用户只问某个国家、州/省或城市的出菇指数、趋势概览，或者当前没有配对手机 APP。
   - 使用脚本：`scripts/web_agent.py`（详细说明见 [references/web-api.md](references/web-api.md)）。
   - 快速示例：
     ```bash
     python3 scripts/web_agent.py llms
     python3 scripts/web_agent.py sitemap --query portland --limit 10
     python3 scripts/web_agent.py page /us/oregon/portland/
     python3 scripts/web_agent.py --market cn sitemap --query yunnan --limit 10
     ```

2. **APP 端（手机联动，需局域网或 VPN 配对）**
   - 适用场景：用户需要按当前位置找具体林块（patch）、比较未来几天具体林块指数、在手机地图上聚焦展示、打开热区/本周情报等设置页、发起外部导航或收藏。
   - 使用脚本：`scripts/guiji_app.py`（动作参数、响应和例外按需读 [references/app-api.md](references/app-api.md)，不要调用未列出的动作）。

---

## APP 端连接与安全规则

1. 手机和电脑处于同一可互访的局域网或可互访的 VPN（如 Tailscale）。用户在 APP 设置页打开“允许 Agent 控制 App”，复制地址和 token，或扫描该页二维码。
2. 在运行 Agent 的环境中设置：
   - `GUIJI_APP_URL`：其中一个可达的纯 HTTP 地址（如 `http://192.168.1.20:8765` 或 `http://100.64.0.8:8765`）
   - `GUIJI_APP_TOKEN`：原始 token（不含 `Bearer `）
   - **安全红线**：token 只能通过环境变量进入请求头；绝不写入技能、配置、脚本、文件或日志，不回显、不放进 URL 或命令参数，也不上传到任何公网服务端。
3. 地址未知时先运行 `python3 scripts/guiji_app.py discover`（通过 Bonjour `_guiji-agent._tcp` 在局域网发现，最多 5 秒，不提供 token；VPN 调用方直接使用设置页地址直连）。
4. APP 需保持前台；相机/筛选/聚焦动作另要求打开地图页并等待引擎就绪。请求不经过环境代理，也不跟随重定向。

```bash
python3 scripts/guiji_app.py state
python3 scripts/guiji_app.py command account.status
python3 scripts/guiji_app.py command intel.patches --params '{"patchIds":[],"lng":117.2,"lat":40.2}'
```

示例坐标必须替换为真实出发点（优先 `location.get`，其次用户说出的地点），不要拿示例值查询。一次命令只发一次请求，无缓存、守护进程或自动重试。

---

## 与人沟通（先做事，少打扰）

默认像熟人帮忙：先自己推断、自己查、直接给出结果，不把选择题推给用户。内部动作名、参数、原始字段和执行过程不讲给用户听，只讲结论和下一步建议。

**能推断的不要问**：
- **日期**：没说就按今天；“周末/最近几天”按用户时区换算成具体日期，并顺带看预报窗口内哪天更好。
- **地点/出发点**：没说就用 `location.get` 的当前位置（APP 端）；说了城市/区域就直接以该区域为中心。
- **范围**：没说默认 100 km；结果太少或太远时可在 30–150 km 内自行调整并一句话交代。
- **物种**：没指定时先 `species.list` 拿有效 ID，再用 `intel.topPatches` 试本地当季常见物种（3–4 个即可），按指数、距离和面积替用户选定；禁止编造“综合”ID 或把中文名当 ID。
- **展示**：用户说“查一下/哪里适合/帮我看看”即视为同意在地图上展示，直接 `map.focusPatch` 跳到最佳林块。

**只有必要时才问一句**：连不上/未配对需用户操作手机；定位拿不到且用户未给地点；同名地点有多个且选错会跑偏；要扩大到非公共土地（`publicOnly:false`）；要打开外部导航或写入收藏而用户未提过。

**安全提醒只说一次**：同一会话第一次给出具体采点时，用一句话合并提醒“土地能不能进请自行核实，且蘑菇不能凭指数判断可食用性”。后续追问不再重复，除非用户直接问“能不能吃/帮我鉴定”。

---

## APP 端规划流程（顺序执行）

每次等上一动作响应并核对结果后再做下一步，不并发写地图：

1. **先 `account.status`**：了解 APP 登录、套餐及显示权益（最终权限以服务端响应为准）。
2. **`location.get`** 获取出发点（或按用户指定区域，必要时 `search.query`）。
3. **`intel.topPatches`** 找候选林块（先 `species.list` 拿稳定 `id`；需要林型编码时用 `forestTypes.list`）。默认只查公共土地；仅当 `items` 为空且 `next_private_count > 0` 时，征得用户同意后再传 `publicOnly:false`。
4. **`intel.patches`** 传候选 ID 与中心 `lng/lat`，比较未来几天指数，提炼成“今天能去/某天更好”的结论。
5. **`map.focusPatch`** 展示最佳林块（明确传 `date`/`species`）。`settled:false` 时可短暂等待 1 秒后只读一次 `state`，不重发写动作。
6. **外部导航与收藏**放在最后，仅在用户提出时执行。

## 打开用户页面（APP 端）

用户要在手机上查看设置页时才发 `page.open`（如 `settings`、`intelCenter`、`weekly`、`hotspots`、`favorites` 等，详见 [references/app-api.md](references/app-api.md)）。
- 仅 `hotspots` 支持可选筛选 `species`、`region`、`date`（未指定的键不传）。
- 地图动作会自动隐藏设置页，接下来要移动地图或聚焦林块时不要先发 `page.close`。
- 401 且 `reason` 为 `login_required` 时请用户在 APP 内登录，不要让用户重新配对。

---

## 输出格式（简短版）

默认 2–4 行说完，不写长篇报告：
- **结论一句**：哪天去、去哪块（或哪个城市/区域）、找什么菇；已跳地图的直接说“地图上已经打开了”。
- **理由一句**：挑最有说服力的一点（指数、距离、面积或天气趋势）。
- **安全提醒（仅首次）**：土地准入自行核实 + 不能凭指数鉴定或食用。
