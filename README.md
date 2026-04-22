# podcast-life-summary

一个面向 GitHub Copilot / VS Code Chat 的 Skill，用于抓取《肥话连篇》最新一期或指定单集 shownotes，判断是否属于生活分享内容，并整理成结构化 Markdown。

## 仓库结构

```text
.
├── .github/
│   └── skills/
│       └── podcast-life-summary/
│           ├── SKILL.md
│           ├── assets/
│           │   ├── category-rules.md
│           │   └── output-template.md
│           ├── scripts/
│           │   └── fetch_latest.py
│           └── deps/
│               └── amap-lbs/
│                   ├── package.json
│                   ├── package-lock.json
│                   ├── index.js
│                   └── scripts/
│                       └── poi-search.js
├── .gitignore
└── README.md
```

## 功能

- 处理最新一期，或用户明确指定的单集
- 判断该期是否属于生活分享
- 按 好物推荐 / 美食分享 / 影音推荐 / 其他 生成 Markdown
- 保留时间戳与图片
- 对美食条目使用高德 POI 搜索补充城市信息

## 依赖

- Python 3.10+
- Node.js 18+
- 高德 Web Service Key

安装 Node 依赖：

```bash
cd .github/skills/podcast-life-summary/deps/amap-lbs
npm install
```

## 使用方式

该仓库本身是一个 Skill 包，入口说明见：

- `.github/skills/podcast-life-summary/SKILL.md`

核心脚本：

- `.github/skills/podcast-life-summary/scripts/fetch_latest.py`
- `.github/skills/podcast-life-summary/deps/amap-lbs/scripts/poi-search.js`

## 输出

运行时默认输出到：

```text
output/podcast-life-summary/
```

该目录属于运行产物，不纳入版本控制。

## License

本仓库使用 MIT License，详见 `LICENSE`。