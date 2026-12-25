"""Local SDK paths and the shared download instructions. No network or JS execution."""
from pathlib import Path

URL = "https://www.live2d.com/zh-CHS/sdk/download/web/"
FILENAME = "live2dcubismcore.min.js"
GUIDE = (
    "制作模型或导出演示视频需要 Cubism SDK for Web。仅拆分 PSD 可跳过。\n"
    f"1. 打开 Live2D 中文官网 {URL}\n"
    "2. 阅读并按需同意页面条款，在 Cubism SDK for Web 下选择“下载最新版”，解压到固定目录。\n"
    f"3. 在 Codex 输入「$live2d 配置 SDK，解压目录是 …」，附上包含 Core/{FILENAME} 的目录。"
    "已下载的用户直接执行第 3 步。"
)


def core_path(value):
    """Resolve the extracted SDK root, its Core folder, or a direct JS path."""
    if not value:
        return None
    path = Path(value).expanduser()
    if path.is_dir():
        for file in (path / "Core" / FILENAME, path / FILENAME):
            if file.is_file():
                return file.resolve()
        return None
    if path.suffix.lower() == ".js" and path.is_file():
        return path.resolve()
    return None


def require_core(value):
    file = core_path(value)
    if not file:
        raise ValueError(f"找不到 Core/{FILENAME}。请检查是否已解压及 CUBISM_CORE 路径。\n{GUIDE}")
    return file
