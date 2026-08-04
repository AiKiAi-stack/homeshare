#!/usr/bin/env python3
"""homeshare 下载 worker

轮询 PocketBase 中 status=pending 的 contents 记录，用 yt-dlp 下载视频，
上传到记录后置为 ready；解析/下载失败降级为 link_only（决策 §2 兜底）。
"""
import glob
import logging
import os
import shutil
import tempfile
import time
from typing import Callable, Optional

import requests

LOG = logging.getLogger("homeshare-worker")

STATUS_PENDING = "pending"
STATUS_DOWNLOADING = "downloading"
STATUS_READY = "ready"
STATUS_LINK_ONLY = "link_only"
STATUS_FAILED = "failed"

VIDEO_EXTS = (".mp4", ".mkv", ".webm", ".mov")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")

# 平台域名映射（CONTEXT.md「平台」；与前端 platforms.ts 同规则，改此处需同步）
PLATFORM_HOSTS = {
    "douyin": ("douyin.com", "iesdouyin.com"),
    "xiaohongshu": ("xiaohongshu.com", "xhslink.com", "xhslink.cn"),
    "bilibili": ("bilibili.com", "b23.tv"),
}


def platform_from_url(url: str) -> str:
    """由 URL 主机推导平台；识别不了归 other"""
    host = (url or "").lower()
    for platform, suffixes in PLATFORM_HOSTS.items():
        if any(s in host for s in suffixes):
            return platform
    return "other"


class PbClient:
    """最小 PocketBase API 客户端（superuser 认证，worker 专用）"""

    def __init__(self, base_url: str, session: Optional[requests.Session] = None):
        self.base_url = base_url.rstrip("/")
        self.session = session or requests.Session()
        self.token: Optional[str] = None

    def login(self, email: str, password: str) -> None:
        resp = self.session.post(
            f"{self.base_url}/api/collections/_superusers/auth-with-password",
            json={"identity": email, "password": password},
            timeout=30,
        )
        resp.raise_for_status()
        self.token = resp.json()["token"]

    def _headers(self) -> dict:
        return {"Authorization": self.token} if self.token else {}

    def list_records(self, filter_expr: str, limit: int = 50, collection: str = "contents",
                     sort: str = "created") -> list:
        resp = self.session.get(
            f"{self.base_url}/api/collections/{collection}/records",
            params={"filter": filter_expr, "perPage": limit, "sort": sort},
            headers=self._headers(),
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["items"]

    def create(self, collection: str, fields: dict) -> None:
        resp = self.session.post(
            f"{self.base_url}/api/collections/{collection}/records",
            json=fields,
            headers=self._headers(),
            timeout=30,
        )
        resp.raise_for_status()

    def update(self, record_id: str, fields: dict, files: Optional[dict] = None) -> None:
        if files:
            resp = self.session.patch(
                f"{self.base_url}/api/collections/contents/records/{record_id}",
                data=fields,
                files=files,
                headers=self._headers(),
                timeout=900,
            )
        else:
            resp = self.session.patch(
                f"{self.base_url}/api/collections/contents/records/{record_id}",
                json=fields,
                headers=self._headers(),
                timeout=30,
            )
        resp.raise_for_status()

    def get_platform_cookie(self, platform: str) -> Optional[str]:
        """读取该平台配置的 cookie（platform_cookies，superuser 直通）"""
        try:
            items = self.list_records(f"platform = '{platform}'", limit=1,
                                      collection="platform_cookies", sort="-updated")
        except Exception as e:
            LOG.warning("读取平台 cookie 失败: %s", e)
            return None
        return items[0].get("cookie") if items else None


class DownloadResult:
    def __init__(self, title: str = "", video_path: Optional[str] = None,
                 thumb_path: Optional[str] = None):
        self.title = title
        self.video_path = video_path
        self.thumb_path = thumb_path


def _build_ytdlp_opts(workdir: str, cookie: Optional[str] = None) -> dict:
    """构建 yt-dlp 下载选项（独立函数便于单测，无需安装 yt_dlp）"""
    opts = {
        "outtmpl": os.path.join(workdir, "%(id)s.%(ext)s"),
        "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "merge_output_format": "mp4",
        "writethumbnail": True,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 30,
        # 与 contents.video_file 字段上限一致：防链接指向超大文件拖垮磁盘
        "max_filesize": 512 * 1024 * 1024,
    }
    # 平台 cookie（platform_cookies 集合，UI 配置）优先；文件兜底给高手
    if cookie:
        opts["http_headers"] = {"Cookie": cookie}
    else:
        cookies = os.environ.get("YTDLP_COOKIES", "")
        if cookies and os.path.isfile(cookies):
            opts["cookiefile"] = cookies
    return opts


def download_video(url: str, workdir: str, cookie: Optional[str] = None) -> DownloadResult:
    """按来源下载视频与封面。抖音走免 cookie 分享页路径，其余走 yt-dlp（可带平台 cookie）。

    失败抛异常，由调用方分类处理。
    """
    if _is_douyin_url(url):
        from douyin import download_douyin  # 惰性导入，避免循环依赖

        return download_douyin(url, workdir)

    import yt_dlp  # 懒加载：本机单测无需安装

    with yt_dlp.YoutubeDL(_build_ytdlp_opts(workdir, cookie)) as ydl:
        info = ydl.extract_info(url, download=True)
        if not info:
            raise RuntimeError("yt-dlp 未返回解析结果")
        if "entries" in info:
            raise RuntimeError("不支持播放列表")

    video_id = info.get("id", "video")
    video_path = _pick_file(workdir, video_id, VIDEO_EXTS)
    thumb_path = _pick_file(workdir, video_id, IMAGE_EXTS)
    if not video_path:
        raise RuntimeError("下载未产生视频文件")
    title = info.get("title") or "未命名"
    return DownloadResult(title=str(title)[:500], video_path=video_path, thumb_path=thumb_path)


def _is_douyin_url(url: str) -> bool:
    host = (url or "").lower()
    return "douyin.com" in host or "iesdouyin.com" in host


def _pick_file(workdir: str, prefix: str, exts: tuple) -> Optional[str]:
    for ext in exts:
        matches = glob.glob(os.path.join(workdir, f"{prefix}.*"))
        for m in matches:
            if m.lower().endswith(ext):
                return m
    return None


def is_definitive_parse_failure(e: Exception) -> bool:
    """判定为「确定解析不了」的错误（无需重试），其余视为瞬时错误"""
    msg = str(e).lower()
    return ("unsupported url" in msg or "no video formats" in msg
            or "no supported" in msg or "不支持播放列表" in msg)


def is_env_error(e: Exception) -> bool:
    """服务器环境问题（非链接问题）：应标记 failed 而非 link_only，便于管理员排查"""
    msg = str(e).lower()
    return ("ffmpeg is not installed" in msg or "no space left" in msg
            or "disk full" in msg)


NEEDS_COOKIE_MARKERS = ("fresh cookies", "cookiefile", "cookie", "403",
                        "请先登录", "请登录", "需要登录", "log in", "login")


def is_needs_cookie(e: Exception) -> bool:
    """上游要求浏览器 cookie 才能解析（配置平台 cookie 后可重试）"""
    msg = str(e).lower()
    return any(m in msg for m in NEEDS_COOKIE_MARKERS)


def download_with_retry(url: str, workdir: str, max_retries: int = 2,
                        delay: float = 5.0, cookie: Optional[str] = None,
                        downloader: Callable[[str, str, Optional[str]], DownloadResult] = download_video,
                        sleep: Callable[[float], None] = time.sleep) -> DownloadResult:
    """下载并重试瞬时错误；确定解析失败/环境错误立即放弃"""
    last_error: Optional[Exception] = None
    for attempt in range(max_retries + 1):
        try:
            return downloader(url, workdir, cookie)
        except Exception as e:  # noqa: BLE001 - 统一按失败处理
            last_error = e
            if (is_definitive_parse_failure(e) or is_env_error(e) or is_needs_cookie(e)
                    or attempt >= max_retries):
                raise
            LOG.warning("下载失败（第 %d 次，%ss 后重试）: %s", attempt + 1, delay, e)
            sleep(delay)
    raise last_error  # pragma: no cover - 循环必然 return 或 raise


def process_record(pb: PbClient, record: dict, workdir: str,
                   downloader: Callable[[str, str, Optional[str]], DownloadResult] = download_with_retry) -> None:
    """处理单条记录：pending -> downloading -> ready | link_only | failed"""
    rid = record["id"]
    url = record.get("original_url", "")
    LOG.info("开始处理 %s: %s", rid, url)

    platform = platform_from_url(url)
    cookie = pb.get_platform_cookie(platform) if platform != "other" else None
    pb.update(rid, {"status": STATUS_DOWNLOADING})
    try:
        result = downloader(url, workdir, cookie)
    except Exception as e:
        if is_env_error(e):
            LOG.error("%s 服务器环境错误（非链接问题），标记 failed: %s", rid, e)
            pb.update(rid, {"status": STATUS_FAILED, "error": f"服务器环境问题: {e}"[:500]})
        elif is_needs_cookie(e):
            LOG.warning("%s 需平台 cookie，降级 link_only: %s", rid, e)
            pb.update(rid, {"status": STATUS_LINK_ONLY,
                            "error": "需配置平台 cookie：请在内容处配置后重试"[:500]})
        else:
            LOG.warning("%s 解析/下载失败，降级 link_only: %s", rid, e)
            pb.update(rid, {"status": STATUS_LINK_ONLY, "error": str(e)[:500]})
        return

    fields = {"status": STATUS_READY}
    if result.title:
        fields["title"] = result.title
    files = {}
    handles = []
    try:
        if result.video_path:
            handles.append(open(result.video_path, "rb"))
            files["video_file"] = ("video.mp4", handles[-1], "video/mp4")
        if result.thumb_path:
            handles.append(open(result.thumb_path, "rb"))
            files["poster"] = ("poster.jpg", handles[-1], "image/jpeg")
        pb.update(rid, fields, files or None)
        LOG.info("%s 完成，title=%r", rid, result.title)
    except Exception as e:
        LOG.error("%s 上传失败: %s", rid, e)
        try:
            pb.update(rid, {"status": STATUS_FAILED, "error": f"上传失败: {e}"[:500]})
        except Exception as e2:
            LOG.error("%s 标记 failed 也失败: %s", rid, e2)
            raise
    finally:
        for h in handles:
            h.close()


def _reset_stale(pb: PbClient) -> None:
    """启动时复位卡在 downloading 的残留记录（上次异常退出）"""
    try:
        stale = pb.list_records(f"status = '{STATUS_DOWNLOADING}'")
    except Exception as e:
        LOG.warning("查询残留 downloading 记录失败: %s", e)
        return
    for rec in stale:
        LOG.info("复位残留记录 %s -> pending", rec["id"])
        try:
            pb.update(rec["id"], {"status": STATUS_PENDING})
        except Exception as e:
            LOG.warning("复位 %s 失败: %s", rec["id"], e)


def process_pending(pb: PbClient, base_dir: str,
                    downloader: Callable[[str, str], DownloadResult] = download_with_retry) -> bool:
    """处理当前全部 pending 记录；返回是否还有剩余（供轮询循环判断）"""
    items = pb.list_records(f"status = '{STATUS_PENDING}'")
    for rec in items:
        workdir = tempfile.mkdtemp(dir=base_dir)
        try:
            process_record(pb, rec, workdir, downloader=downloader)
        except Exception as e:
            LOG.error("处理 %s 出错: %s", rec.get("id"), e)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)
    return len(items) > 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    pb_url = os.environ.get("PB_URL", "http://localhost:8090")
    email = os.environ.get("PB_ADMIN_EMAIL", "")
    password = os.environ.get("PB_ADMIN_PASSWORD", "")
    if not email or not password:
        LOG.error("缺少 PB_ADMIN_EMAIL / PB_ADMIN_PASSWORD 环境变量")
        raise SystemExit(1)
    poll = float(os.environ.get("POLL_INTERVAL", "5"))
    base_dir = os.environ.get("DOWNLOAD_DIR", tempfile.mkdtemp(prefix="homeshare-dl-"))
    os.makedirs(base_dir, exist_ok=True)

    pb = PbClient(pb_url)
    while True:
        try:
            pb.login(email, password)
            _reset_stale(pb)
            while process_pending(pb, base_dir):
                pass
        except Exception as e:
            LOG.error("轮询循环出错: %s", e)
        time.sleep(poll)


if __name__ == "__main__":
    main()
