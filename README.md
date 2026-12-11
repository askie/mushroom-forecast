# Mushroom Forecast — Open AI Agent Skill (Web & Mobile App)

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3 Standard Library](https://img.shields.io/badge/Python-3.x%20(Zero%20Deps)-blue.svg)](#quick-start)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1%20(GPTs%20Ready)-orange.svg)](openapi.yaml)

**Mushroom Forecast Agent Skill** is an open, zero-dependency AI agent skill for querying daily **wild mushroom fruiting forecasts** across 51 countries and controlling the **Mushroom Forecast (蘑菇地图)** iOS/Android mobile app over your local network or VPN (such as Tailscale).

Designed to work out of the box with **Claude Code**, **OpenClaw**, **Antigravity**, **Cursor**, **Custom GPTs (GPT Actions)**, and public AI agent skill directories.

> **中文简介**：本仓库是 **蘑菇地图（Mushroom Forecast）** 官方开源的 AI Agent 技能包，整合了**网页端公开出菇预报查询**与**手机 APP 端局域网/VPN 联动控制**两大能力。无需第三方依赖，支持一键接入 Claude、OpenClaw、Antigravity、Cursor 以及 Custom GPTs。

---

## Features

- **Public Web Forecast Skill (`scripts/web_agent.py`)**
  - Query daily mushroom fruiting index (0–100) and active species summaries across 51 countries (US, Europe, China, Japan, Australia, and more).
  - Fetch `llms.txt`, search `sitemap.xml` by region/city name, and extract clean structured JSON (`title`, `description`, `headings`, `jsonLd`, and text excerpt) from public forecast pages.
  - Zero authentication required; ready for both local agents and cloud **Custom GPTs Actions** via [`openapi.yaml`](openapi.yaml).
- **Mobile App Local Control Skill (`scripts/guiji_app.py`)**
  - Control your paired Mushroom Forecast mobile app over LAN or Tailscale VPN.
  - Discover devices via Bonjour (`_guiji-agent._tcp`), read live map/filter state, query top forest patches (`intel.topPatches`, `intel.patches`), focus patches on the 3D map, open hotspot/weekly intel pages, save favorites, and initiate navigation.
  - Local-only security model: pairing tokens are passed strictly via environment variables and never uploaded to public servers.

---

## Repository Structure

```text
mushroom-forecast/
├── SKILL.md              # Standard Agent Skill entry point (routing rules & workflows)
├── README.md             # Installation, CLI, and Custom GPTs integration guide
├── LICENSE               # MIT License
├── openapi.yaml          # OpenAPI 3.1 spec for Custom GPTs Actions (public web only)
├── references/
│   ├── web-api.md        # Public web forecast query reference
│   └── app-api.md        # Mobile app LAN/VPN control API reference
├── scripts/
│   ├── web_agent.py      # Public web forecast CLI (Python 3 stdlib only)
│   └── guiji_app.py      # Mobile app control CLI (Python 3 stdlib only)
└── tests/
    ├── test_web_agent.py
    └── test_guiji_app.py
```

---

## Quick Start

### 1. Install as a Local AI Agent Skill

Clone this repository into your agent's skills directory (for example, `~/.claude/skills/mushroom-forecast`, `~/.gemini/skills/mushroom-forecast`, or `.agents/skills/mushroom-forecast`):

```bash
git clone https://github.com/askie/mushroom-forecast.git ~/.claude/skills/mushroom-forecast
```

No `pip install` needed — both scripts use only the Python 3 standard library.

### 2. Query Public Web Forecasts (CLI)

```bash
# Site overview (llms.txt)
python3 scripts/web_agent.py llms

# Search US / EU / China forecast pages
python3 scripts/web_agent.py sitemap --query portland --limit 10
python3 scripts/web_agent.py sitemap --path /eu/sitemap.xml --query bayern --limit 10
python3 scripts/web_agent.py --market cn page /
python3 scripts/web_agent.py --market cn page /yunnan/dali/

# Extract structured forecast summary for a city
python3 scripts/web_agent.py page /us/oregon/portland/
```

### 3. Control Your Mobile App (LAN / Tailscale)

1. Open the Mushroom Forecast app on your phone → **Settings** → enable **"Allow Agent to control App"** to get your local/VPN address and Bearer token.
2. Export the environment variables in your shell (never hardcode tokens in files or logs):

```bash
export GUIJI_APP_URL="http://192.168.1.20:8765"
read -s GUIJI_APP_TOKEN && export GUIJI_APP_TOKEN
```

3. Run commands:

```bash
python3 scripts/guiji_app.py state
python3 scripts/guiji_app.py command account.status
```

### 4. Import into Custom GPTs (GPT Actions)

1. Open your Custom GPT configuration → **Actions** → **Create new action**.
2. Import [`openapi.yaml`](openapi.yaml) directly from GitHub Raw URL or paste its contents.
3. Save — no API key is required for public web forecast endpoints.

> **Security Note**: Mobile app control requires direct LAN/VPN access and prohibits sending pairing tokens to cloud servers. Therefore, `openapi.yaml` intentionally exposes only public web forecast endpoints.

---

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Safety & Disclaimer

- The fruiting index is an environmental model indicator based on weather and forest data. **Never identify or consume wild mushrooms based on forecast data alone.**
- Always verify local land ownership, permits, and foraging regulations before entering any forest area.

## Links

- Official Website: [https://mushroom-forecast.com](https://mushroom-forecast.com)
- China Portal: [https://mushroom-forecast.com/cn/](https://mushroom-forecast.com/cn/)
- Mobile App: [iOS App Store](https://apps.apple.com/app/id6811841141) · [Google Play](https://play.google.com/store/apps/details?id=pub.dhf.zuji)
