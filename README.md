# mushroom-forecast

面向所有人的 **Mushroom Forecast（蘑菇地图）** 开源 Agent 技能仓库。

一套核心能力，同时支持两种使用形态：
- **本地 Agent 技能包**（Claude Code、OpenClaw、Antigravity、Cursor 及各类 Agent 技能目录网站）：完整支持 **网页端公开预报查询** + **手机 APP 端局域网/VPN 联动控制**。
- **云端 GPT（Custom GPTs Actions）**：通过仓库内置的 `openapi.yaml` 直接接入 **网页端公开预报查询**。

---

## 目录结构

```text
mushroom-forecast/
├── SKILL.md              # 技能总入口（含标准元数据与网页端/APP端分工规则）
├── README.md             # 安装、使用与发布说明
├── LICENSE               # MIT 开源协议
├── openapi.yaml          # 专供 Custom GPTs Actions 导入的公开接口规范
├── references/
│   ├── web-api.md        # 网页端公开查询规范
│   └── app-api.md        # 手机 APP 端内网控制 API 规范
├── scripts/
│   ├── web_agent.py      # 网页端查询脚本（仅依赖 Python 3 标准库）
│   └── guiji_app.py      # APP 端控制脚本（仅依赖 Python 3 标准库）
└── tests/
    ├── test_web_agent.py
    └── test_guiji_app.py
```

---

## 快速开始

### 1. 作为本地 Agent 技能安装

将本仓库克隆到你的 Agent 技能目录（例如 `~/.claude/skills/mushroom-forecast`、`~/.gemini/skills/mushroom-forecast` 或项目内的 `.agents/skills/mushroom-forecast`）：

```bash
git clone https://github.com/askie/mushroom-forecast.git ~/.claude/skills/mushroom-forecast
```

无需安装任何第三方依赖（仅需 Python 3）。

### 2. 直接在命令行使用

**网页端公开预报查询（无需账号或配对）：**

```bash
# 查看站点总览
python3 scripts/web_agent.py llms

# 搜索地区或城市页面
python3 scripts/web_agent.py sitemap --query portland --limit 10
python3 scripts/web_agent.py --market cn sitemap --query yunnan --limit 10

# 提取结构化预报摘要
python3 scripts/web_agent.py page /us/oregon/portland/
```

**手机 APP 端控制（需局域网或 Tailscale 内网配对）：**

1. 在手机上的蘑菇地图 APP 设置页打开「允许 Agent 控制 App」，获取地址与 token。
2. 在终端或运行环境中设置环境变量（不要把 token 写入代码或日志）：

```bash
export GUIJI_APP_URL="http://192.168.1.20:8765"
read -s GUIJI_APP_TOKEN && export GUIJI_APP_TOKEN
```

3. 读取状态或发送动作：

```bash
python3 scripts/guiji_app.py state
python3 scripts/guiji_app.py command account.status
```

### 3. 导入到 Custom GPTs（GPT Actions）

1. 在 ChatGPT 中创建或编辑你的 Custom GPT，进入 **Actions → Create new action**。
2. 点击 **Import from URL** 或直接粘贴本仓库中的 `openapi.yaml` 内容。
3. 保存即可使用网页端公开预报查询能力（无需配置鉴权）。

> 说明：手机 APP 控制依赖局域网/VPN 直连且禁止将配对 token 上传公网，因此仅限本地 Agent 使用，不包含在 `openapi.yaml` 中。

---

## 运行测试

```bash
python3 -m unittest discover -s tests -v
```

## 安全与免责声明

- 手机 APP 配对 token 仅通过环境变量传入本地请求头，绝不写入文件、URL 或上传至任何第三方服务器。
- 出菇指数与预报日期仅为环境模型参考，采集前请自行核实土地权属与准入规则，且**切勿凭指数鉴定蘑菇种类或判断是否可食用**。
