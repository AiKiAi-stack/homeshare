"""抖音免 cookie 下载：走公开分享页 iesdouyin.com/share/video/{id} 的 _ROUTER_DATA

yt-dlp 的 DouyinIE 需要 s_v_web_id cookie + a_bogus 签名（无法匿名导出），
而分享页是公开静态页，HTML 内嵌 _ROUTER_DATA 含标题与视频地址（playwm 带水印，
换成 play 即无水印）。用户不在乎水印，此路径无需任何登录态。
"""
import json
import logging
import os
import re
from typing import Optional

import requests

LOG = logging.getLogger("homeshare-worker")

MAX_FILESIZE = 512 * 1024 * 1024  # 与 contents.video_file 字段上限一致
DOWNLOAD_CHUNK = 1 << 16

_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1")

SHARE_PAGE_RE = re.compile(r"/share/video/(\d+)")
VIDEO_PAGE_RE = re.compile(r"/video/(\d+)")
SHORT_LINK_RE = re.compile(r"v\.douyin\.com/([A-Za-z0-9_-]+)")

ROUTER_DATA_RE = re.compile(r"_ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", re.S)


class DouyinParseError(RuntimeError):
    """抖音解析失败（链接问题），调用方按 link_only 降级"""


class DouyinEnvError(RuntimeError):
    """服务器环境问题（网络异常等），调用方按 failed 处理"""


def is_douyin_url(url: str) -> bool:
    host = (url or "").lower()
    return "douyin.com" in host or "iesdouyin.com" in host


def _extract_aweme_id(url: str) -> Optional[str]:
    for pat in (SHARE_PAGE_RE, VIDEO_PAGE_RE):
        m = pat.search(url)
        if m:
            return m.group(1)
    return None


def resolve_url(url: str, session: requests.Session) -> str:
    """跟随重定向拿最终 URL（短链 v.douyin.com -> 分享页/视频页）"""
    try:
        resp = session.get(url, allow_redirects=True, timeout=30,
                           headers={"User-Agent": _UA})
        return resp.url
    except requests.RequestException as e:
        raise DouyinEnvError(f"抖音短链解析请求失败: {e}") from e


def parse_share_page(html: str) -> dict:
    """从分享页 HTML 提取 {title, play_urls, cover_urls}"""
    m = ROUTER_DATA_RE.search(html)
    if not m:
        raise DouyinParseError("分享页未找到 _ROUTER_DATA")
    try:
        data = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        raise DouyinParseError(f"分享页 _ROUTER_DATA 解析失败: {e}") from e

    loader = data.get("loaderData", {})
    item = None
    for val in loader.values():
        info_res = (val or {}).get("videoInfoRes") or {}
        item_list = info_res.get("item_list") or []
        if item_list:
            item = item_list[0]
            break
    if not item:
        raise DouyinParseError("分享页无视频数据")

    video = item.get("video", {}) or {}
    play_urls = []
    for u in ((video.get("play_addr") or {}).get("url_list") or []):
        if u and u not in play_urls:
            play_urls.append(u)
    if not play_urls:
        raise DouyinParseError("分享页无视频地址")

    cover_urls = []
    for u in ((video.get("cover") or {}).get("url_list") or []):
        if u and u not in cover_urls:
            cover_urls.append(u)

    return {
        "title": item.get("desc") or "",
        "play_urls": play_urls,
        "cover_urls": cover_urls,
    }


def _without_watermark(url: str) -> str:
    """playwm -> play 得无水印源；其余原样"""
    return url.replace("/playwm/", "/play/")


def fetch_video_info(aweme_id: str, session: requests.Session) -> dict:
    """抓取分享页并解析视频信息"""
    page_url = f"https://www.iesdouyin.com/share/video/{aweme_id}/"
    try:
        resp = session.get(page_url, timeout=30,
                           headers={"User-Agent": _UA, "Referer": "https://www.douyin.com/"})
        resp.raise_for_status()
    except requests.RequestException as e:
        raise DouyinEnvError(f"抖音分享页请求失败: {e}") from e
    return parse_share_page(resp.text)


def _download_file(url: str, dest: str, session: requests.Session) -> None:
    """流式下载并做大小上限检查；失败抛 DouyinEnvError"""
    try:
        with session.get(url, stream=True, timeout=60,
                         headers={"User-Agent": _UA, "Referer": "https://www.douyin.com/"}) as resp:
            resp.raise_for_status()
            total = 0
            with open(dest, "wb") as f:
                for chunk in resp.iter_content(DOWNLOAD_CHUNK):
                    if chunk:
                        total += len(chunk)
                        if total > MAX_FILESIZE:
                            raise DouyinParseError(f"文件超过 {MAX_FILESIZE} 字节上限")
                        f.write(chunk)
    except requests.RequestException as e:
        raise DouyinEnvError(f"抖音文件下载失败: {e}") from e


def download_douyin(url: str, workdir: str,
                    session: Optional[requests.Session] = None) -> "DownloadResult":
    """抖音链接免 cookie 下载：解析分享页 -> 下载视频（无水印优先）+ 封面"""
    from worker import DownloadResult  # 惰性导入，避免与 worker.py 循环依赖

    session = session or requests.Session()

    final_url = resolve_url(url, session)
    aweme_id = _extract_aweme_id(final_url) or _extract_aweme_id(url)
    if not aweme_id:
        raise DouyinParseError(f"无法从链接解析抖音视频 ID: {url}")

    info = fetch_video_info(aweme_id, session)
    title = info["title"] or f"抖音视频 {aweme_id}"

    video_url = _without_watermark(info["play_urls"][0])
    video_path = os.path.join(workdir, f"{aweme_id}.mp4")
    try:
        _download_file(video_url, video_path, session)
    except DouyinEnvError:
        LOG.warning("无水印源下载失败，回退带水印源: %s", video_url)
        _download_file(info["play_urls"][0], video_path, session)

    thumb_path = None
    if info["cover_urls"]:
        thumb_path = os.path.join(workdir, f"{aweme_id}.jpg")
        try:
            _download_file(info["cover_urls"][0], thumb_path, session)
        except Exception:
            thumb_path = None

    result = DownloadResult(title=str(title)[:500], video_path=video_path,
                            thumb_path=thumb_path)
    if os.path.getsize(video_path) < 1024:
        raise DouyinParseError("下载文件过小，疑似非视频内容")
    return result
