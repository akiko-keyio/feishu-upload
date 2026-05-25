---
name: md2feishu
description: "Upload Markdown files to Feishu (Lark) cloud docs. Use when user asks to publish or sync Markdown to Feishu."
---

# md2feishu

Upload local Markdown → Feishu cloud docs. Auto-uploads local images referenced in the Markdown.

## Setup

```bash
// turbo
pip install -r "<SKILL_DIR>/scripts/requirements.txt"
```

First-time config — write to `<SKILL_DIR>/scripts/.env`:

```bash
FEISHU_APP_ID=cli_xxxx
FEISHU_APP_SECRET=xxxx
DEFAULT_PARENT_FOLDER_TOKEN=xxxx
```

To get these values:
1. Create app at https://open.feishu.cn/app → add permissions: `drive:drive:write`, `docx:document`, `drive:file:upload`
2. Open target folder in Feishu → `...` → Settings → add your app → copy folder token from URL

## Usage

```bash
python "<SKILL_DIR>/scripts/upload.py" --single-file "path/to/file.md" --resolve-root "repo/root"
python "<SKILL_DIR>/scripts/upload.py" --single-file A.md --single-file B.md --resolve-root "."
python "<SKILL_DIR>/scripts/upload.py" --markdown-dir "path/to/folder" --resolve-root "."
```

- `--resolve-root` resolves relative image paths in Markdown
- `--folder-token TOKEN` overrides `.env` target folder

## Troubleshooting

- `parent node not exist` → wrong folder token or app not authorized for that folder
- Images missing → add `--resolve-root` pointing to repo root

## Constraints

- **Never expose `FEISHU_APP_SECRET`** in chat. Keys live only in `.env`.
