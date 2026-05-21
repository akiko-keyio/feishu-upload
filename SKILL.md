---
name: feishu-upload
description: "将本地 Markdown 文件上传到飞书云文档。触发条件：用户要求把 Markdown 上传到飞书、同步飞书文档、或用飞书工具导入时。支持单文件或整目录上传，自动解析并上传本地图片。基于 github.com/jakerqin/markdown2feishuDoc。"
---

# feishu-upload

将本地 Markdown 上传到飞书云文档，自动处理本地图片。

## 1. 安装依赖

```bash
pip install -r "<SKILL_DIR>/scripts/requirements.txt"
```



## 2. 飞书端配置（首次使用必须完成）

### 2.1 创建飞书自建应用

1. 访问 [飞书开放平台](https://open.feishu.cn/app)，创建企业自建应用。
2. 在「权限管理」中添加以下权限：
   - `drive:drive:readonly` — 查看云空间文件
   - `drive:drive:write` — 创建、编辑、上传云空间文件
   - `docx:document` — 查看、创建云文档
   - `drive:file:upload` — 上传文件
   - `drive:drive` — 查看、评论、编辑和管理云空间中所有文件
3. 发布应用版本（管理员审批通过后方可使用）。
4. 记下 **App ID** 和 **App Secret**。

### 2.2 配置目标文件夹权限

1. 在飞书云文档中打开目标文件夹。
2. 点击 `...` → 设置 → 成员管理 → 添加你的应用。
3. 从浏览器地址栏获取 **folder token**（URL 最后一段）：
   ```
   https://xxx.feishu.cn/drive/folder/xxxxxxxxxxxxx
                                       ↑ folder_token
   ```

### 2.3 写入 .env

在 `<SKILL_DIR>/scripts/.env` 中填入：

```bash
FEISHU_APP_ID=cli_xxxx
FEISHU_APP_SECRET=xxxx
DEFAULT_PARENT_FOLDER_TOKEN=xxxx
```

> **安全**：禁止在聊天中暴露 `FEISHU_APP_SECRET`。`.env` 不应提交到 Git。

## 3. 用法

以下 `<UPLOAD>` 代表 `<SKILL_DIR>/scripts/upload.py` 的绝对路径。

### 单文件上传

```bash
python "<UPLOAD>" --single-file "path/to/file.md" --resolve-root "path/to/repo"
```

### 多文件上传

```bash
python "<UPLOAD>" --single-file A.md --single-file B.md --resolve-root "path/to/repo"
```

### 目录批量上传

```bash
python "<UPLOAD>" --markdown-dir "path/to/md_folder" --resolve-root "path/to/repo"
```

## 4. 参数

`--single-file` 与 `--markdown-dir` 二选一，至少指定一个。

| 参数 | 说明 |
|------|------|
| `--single-file PATH` | 上传单个 `.md` 文件，绝对路径。可多次指定以上传多个文件。 |
| `--markdown-dir DIR` | 递归扫描目录下所有 `.md` 并上传。与 `--single-file` 互斥。 |
| `--resolve-root DIR` | 仓库根目录的绝对路径，用于解析 Markdown 中的相对图片引用（如 `../../figures/a.png` → `<DIR>/figures/a.png`）。 |
| `--folder-token TOKEN` | 飞书目标文件夹 token，覆盖 `.env` 中的 `DEFAULT_PARENT_FOLDER_TOKEN`。 |
| `--env-file PATH` | 额外 `.env` 文件路径。加载顺序：脚本目录 `.env` → cwd `.env` → 此文件，同名键依次覆盖。 |

## 5. 排错

| 错误信息 | 原因与解决 |
|----------|-----------|
| `parent node not exist` | `DEFAULT_PARENT_FOLDER_TOKEN` 错误，或应用未被授权访问该文件夹（见 §2.2） |
| `请在 .env 中设置 FEISHU_APP_ID…` | `.env` 未创建或路径不对，参照 §2.3 和 `.env.example` |
| 图片未显示 | Markdown 中图片为相对路径时需加 `--resolve-root` 指向仓库根 |
