from __future__ import annotations

import os
import re
from typing import List, Optional
from urllib.parse import unquote


def _strip_leading_parent_segments(rel: str) -> str:
    norm = rel.replace("\\", "/").lstrip("/")
    while norm.startswith("../"):
        norm = norm[3:].lstrip("/")
    return norm


def resolve_local_image_path(
    file_path: str, raw_src: str, extra_roots: Optional[List[str]] = None
) -> Optional[str]:
    raw_src = raw_src.strip()
    if raw_src.startswith(("http://", "https://")):
        return None

    if extra_roots is None:
        root = os.getenv("MARKDOWN_RESOLVE_ROOT", "").strip()
        extra_roots = [root] if root else []

    candidates: list[str] = []
    md_dir = os.path.dirname(os.path.abspath(file_path))
    candidates.append(os.path.normpath(os.path.join(md_dir, raw_src)))

    under_root = _strip_leading_parent_segments(raw_src)
    for root in extra_roots:
        root_abs = os.path.abspath(root)
        if not os.path.isdir(root_abs):
            continue
        candidates.append(os.path.normpath(os.path.join(root_abs, under_root)))

    seen: set[str] = set()
    for c in candidates:
        if c in seen:
            continue
        seen.add(c)
        decoded = unquote(c)
        if os.path.isfile(decoded):
            return decoded
    return None


class MarkdownParser:
    def __init__(self, markdown_dir):
        self.markdown_dir = markdown_dir
        
    def get_markdown_files(self):
        markdown_files = []
        for root, dirs, files in os.walk(self.markdown_dir):
            for file in files:
                if file.endswith('.md'):
                    rel_dir = os.path.relpath(root, self.markdown_dir)
                    if rel_dir == '.':
                        rel_dir = ''
                    markdown_files.append({
                        'path': unquote(os.path.join(root, file)),
                        'name': os.path.splitext(file)[0],
                        'folder': rel_dir
                    })
        return markdown_files
    
    @staticmethod
    def extract_images_from_markdown(
        file_path, content, extra_roots: Optional[List[str]] = None
    ):
        image_paths: list[str] = []
        pattern = r"!\[.*?\]\((.*?)\)"
        matches = re.findall(pattern, content)
        for match in matches:
            resolved = resolve_local_image_path(file_path, match, extra_roots=extra_roots)
            if resolved:
                image_paths.append(resolved)
        return image_paths
