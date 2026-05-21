# Feishu Upload

将本地 Markdown 文件上传到飞书云文档的 Agent Skill。支持上传单个 `.md` 文件，保留原始 Markdown 中的公式与图片；也支持递归上传整个目录并在飞书端保持对应的文件夹结构。

## How to Use

安装此 Skill 后，可以直接在 Agent 对话中使用：

> "把 paper/manuscript.md 上传到飞书"

> "把 paper/ 目录下的所有 Markdown 上传到飞书"

## Setup

首次使用前需完成飞书端配置，步骤参照 [markdown2feishuDoc README §2–§4](https://github.com/jakerqin/markdown2feishuDoc#2-%E5%88%9B%E5%BB%BA%E9%A3%9E%E4%B9%A6%E8%87%AA%E5%BB%BA%E5%BA%94%E7%94%A8)，然后将 App ID、App Secret、Folder Token 填入 `scripts/.env`（模板见 `scripts/.env.example`）。你也可以要求 Agent 协助完成飞书端配置。

## Acknowledgement

- 基于 [jakerqin/markdown2feishuDoc](https://github.com/jakerqin/markdown2feishuDoc)（MIT License）开发，改进了图片路径解析逻辑，并封装为 Agent Skill。
- 依赖：`requests`、`python-dotenv`、`lark-oapi`、`Pillow`
