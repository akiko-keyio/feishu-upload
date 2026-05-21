"""飞书 Markdown 上传 — 独立 CLI 入口。

凭证从同目录 .env 或 --env-file 读取。
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent

# 确保同目录模块可导入
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))


def _bootstrap_dotenv(env_file: str | None) -> None:
    from dotenv import load_dotenv

    # 1. skill 目录下的 .env
    skill_env = SCRIPT_DIR / ".env"
    if skill_env.is_file():
        load_dotenv(skill_env)
    # 2. cwd 的 .env
    load_dotenv()
    # 3. 用户显式指定（覆盖）
    if env_file:
        p = Path(env_file)
        if not p.is_file():
            sys.exit(f"--env-file 不存在: {env_file}")
        load_dotenv(p, override=True)


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="将本地 Markdown 批量或单文件导入飞书云文档。",
    )
    p.add_argument("--env-file", type=str, default=None,
                   help="额外 .env 路径（覆盖默认值）。")
    p.add_argument("--markdown-dir", type=str, default=None,
                   help="递归扫描 .md 的根目录。")
    p.add_argument("--single-file", action="append", default=None, metavar="PATH",
                   help="仅上传指定 .md 文件（可重复）。")
    p.add_argument("--resolve-root", type=str, default=None,
                   help="图片相对路径解析根目录。")
    p.add_argument("--folder-token", type=str, default=None,
                   help="飞书目标文件夹 token（覆盖 .env）。")
    return p


def run_migration(
    markdown_dir: str | None = None,
    *,
    explicit_files: list[dict[str, Any]] | None = None,
    root_folder_token: str | None = None,
) -> None:
    from feishu_client import FeishuClient
    from markdown_parser import MarkdownParser

    token = (root_folder_token or os.getenv("DEFAULT_PARENT_FOLDER_TOKEN", "")).strip()
    feishu_client = FeishuClient()

    if explicit_files is not None:
        markdown_files = list(explicit_files)
        if not markdown_files:
            print("explicit_files 为空，退出"); return
    else:
        md_dir = (markdown_dir or os.getenv("LOCAL_MARKDOWN_DIR", "")).strip()
        if not md_dir or not os.path.exists(md_dir):
            print("请指定 --markdown-dir 或 .env LOCAL_MARKDOWN_DIR"); return
        markdown_parser = MarkdownParser(md_dir)
        markdown_files = markdown_parser.get_markdown_files()

    app_id = os.getenv("FEISHU_APP_ID")
    app_secret = os.getenv("FEISHU_APP_SECRET")
    if not app_id or not app_secret or app_id == "your_feishu_app_id":
        print("请在 .env 中设置 FEISHU_APP_ID 与 FEISHU_APP_SECRET"); return
    if not token:
        print("请设置 DEFAULT_PARENT_FOLDER_TOKEN 或 --folder-token"); return

    try:
        print(f"开始上传，共 {len(markdown_files)} 个文件")
        folder_mapping: dict[str, str] = {"": token}

        for file_info in markdown_files:
            file_path = file_info["path"]
            file_name = str(file_info["name"]).rsplit(" ", 1)[0]
            folder_path = file_info.get("folder") or ""
            print(f"  处理: {file_path}")

            parent_token = token
            if folder_path:
                for part in folder_path.split(os.sep):
                    if not part:
                        continue
                    current_path = os.path.join("", part) if not folder_path else folder_path
                    if current_path not in folder_mapping:
                        parent = folder_mapping.get(os.path.dirname(current_path), token)
                        folder_mapping[current_path] = feishu_client.create_folder(part, parent)
                    parent_token = folder_mapping[current_path]

            feishu_client.import_md_to_docx(file_path, file_name, parent_token)
            print(f"  完成: {file_name}")

        print("全部上传完成！")
    except Exception as e:
        print(f"错误: {e!s}")
    finally:
        if os.path.exists("./temp"):
            shutil.rmtree("./temp")


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()
    _bootstrap_dotenv(args.env_file)

    if args.resolve_root:
        os.environ["MARKDOWN_RESOLVE_ROOT"] = str(Path(args.resolve_root).resolve())
    if args.folder_token:
        os.environ["DEFAULT_PARENT_FOLDER_TOKEN"] = args.folder_token.strip()
    if args.markdown_dir:
        os.environ["LOCAL_MARKDOWN_DIR"] = str(Path(args.markdown_dir).resolve())

    if args.single_file:
        explicit: list[dict[str, str]] = []
        for raw in args.single_file:
            path = Path(raw).expanduser().resolve()
            if not path.is_file():
                sys.exit(f"文件不存在: {raw}")
            if path.suffix.lower() != ".md":
                sys.exit(f"需为 .md 文件: {raw}")
            explicit.append({"path": str(path), "name": path.stem, "folder": ""})
        run_migration(explicit_files=explicit, root_folder_token=args.folder_token)
    else:
        md_dir = args.markdown_dir or os.getenv("LOCAL_MARKDOWN_DIR")
        if not md_dir:
            sys.exit("请指定 --markdown-dir 或 .env LOCAL_MARKDOWN_DIR")
        run_migration(markdown_dir=str(Path(md_dir).resolve()), root_folder_token=args.folder_token)


if __name__ == "__main__":
    main()
