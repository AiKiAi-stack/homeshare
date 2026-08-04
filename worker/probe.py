"""探针：旁路全链路复验各平台解析链路（CONTEXT.md「探针」「金链接」，ADR-0001）

机制：取该平台最近 status=ready 的 contents 记录当金链接，全链路复验
（解析 → 下载 → 校验 → 删临时文件），结果写入 probe_runs 集合。
金链接过期自动换下一条；池空记 untested（未监测）。失败分类：
link_expired / parser_drift / anti_crawl / watermark_source_down / env。
"""
import json
import logging
import os
import re
import shutil
import sys
import tempfile
from typing import Callable, Optional

import requests

from worker import DownloadResult, PbClient, download_video, is_definitive_parse_failure, is_env_error
from douyin import DouyinEnvError, DouyinParseError, download_douyin, parse_share_page

LOG = logging.getLogger("homeshare-worker")

PLATFORM_HOSTS = {
    "douyin": ("douyin.com", "iesdouyin.com"),
    "xiaohongshu": ("xiaohongshu.com", "xhslink.com"),
    "bilibili": ("bilibili.com", "b23.tv"),
    "kuaishou": ("kuaishou.com", "v.kuaishou.com"),
}
DEFAULT_PLATFORMS = ("douyin",)
GOLDEN_LIMIT = 3
EVIDENCE_MAX = 4000
_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) "
       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1")
ANTI_CRAWL_MARKERS = ("验证码", "安全验证", "人机验证", "captcha", "滑动验证")
LINK_DEAD_MARKERS = ("视频不存在", "作品不存在", "已删除", "not found", "video unavailable",
                     "this video has been removed")


def platform_from_url(url: str) -> str:
    """由 URL 主机推导平台；识别不了归 other"""
    host = (url or "").lower()
    for platform, suffixes in PLATFORM_HOSTS.items():
        if any(s in host for s in suffixes):
            return platform
    return "other"


def list_golden_links(pb: PbClient, platform: str, limit: int = GOLDEN_LIMIT) -> list:
    """该平台最近 ready 的金链接（按 URL 主机过滤，保证同源）"""
    try:
        items = pb.list_records("status = 'ready'", limit=50, sort="-created")
    except Exception as e:
        LOG.warning("查询金链接失败: %s", e)
        return []
    matched = [r for r in items if platform_from_url(r.get("original_url", "")) == platform]
    return matched[:limit]


def evidence_from_html(html: str, max_len: int = EVIDENCE_MAX) -> str:
    """从分享页 HTML 提取证据（结构漂移/反爬时留档供修复定位）"""
    if not html:
        return ""
    m = re.search(r"_ROUTER_DATA\s*=\s*(\{.*?\})\s*</script>", html, re.S)
    snippet = m.group(1) if m else html
    snippet = re.sub(r"\s+", " ", snippet).strip()
    return snippet[:max_len]


def classify_douyin(status: int, html: str) -> Optional[str]:
    """抖音分享页失败分类：返回分类值；None 表示可继续解析下载

    解析成功即放行（健康页 HTML 常含 verify/waf 字样脚本，不能据此判反爬）；
    解析失败后，再用反爬标记区分 anti_crawl 与 parser_drift。
    """
    low = (html or "").lower()
    if status == 404 or any(m in low for m in LINK_DEAD_MARKERS):
        return "link_expired"
    if status == 403:
        return "anti_crawl"
    if status != 200:
        return "env"
    try:
        parse_share_page(html)
    except DouyinParseError:
        if any(m in low for m in ANTI_CRAWL_MARKERS):
            return "anti_crawl"
        return "parser_drift"
    return None


def classify_ytdlp_error(e: Exception) -> str:
    """yt-dlp 平台失败分类（金链接曾 ready，失败多半是上游变了）"""
    msg = str(e).lower()
    if "404" in msg or "not found" in msg or any(m in msg for m in LINK_DEAD_MARKERS):
        return "link_expired"
    if is_definitive_parse_failure(e):
        return "parser_drift"
    if is_env_error(e):
        return "env"
    return "unknown"


def fetch_share_page(url: str, session: requests.Session):
    """解析短链 + 抓分享页，返回 (status_code, html, final_url)；网络错误抛 DouyinEnvError"""
    try:
        resp = session.get(url, allow_redirects=True, timeout=30,
                           headers={"User-Agent": _UA, "Referer": "https://www.douyin.com/"})
    except requests.RequestException as e:
        raise DouyinEnvError(f"抖音页面请求失败: {e}") from e
    return resp.status_code, resp.text, resp.url


def _probe_douyin(pb: PbClient, platform: str, base_dir: str,
                  session: Optional[requests.Session] = None) -> dict:
    """抖音平台探针：分类 → 全链路下载 → 写 probe_runs"""
    golden = list_golden_links(pb, platform)
    if not golden:
        return {"platform": platform, "status": "untested", "classification": "",
                "error": "金链接池为空：近期无该平台 ready 记录", "golden_link": "", "evidence": ""}

    session = session or requests.Session()
    for rec in golden:
        url = rec.get("original_url", "")
        workdir = tempfile.mkdtemp(dir=base_dir)
        try:
            status, html, final_url = fetch_share_page(url, session)
            classification = classify_douyin(status, html)
            if classification == "link_expired":
                LOG.info("%s 金链接过期，换下一条: %s", platform, url)
                continue
            if classification:
                return {"platform": platform, "status": "failed", "classification": classification,
                        "error": f"解析链路异常: {classification}",
                        "golden_link": url, "evidence": evidence_from_html(html)}
            result = download_douyin(url, workdir, session)
            _validate_result(result)
            return {"platform": platform, "status": "ok", "classification": "",
                    "error": "", "golden_link": url, "evidence": ""}
        except DouyinParseError as e:
            return {"platform": platform, "status": "failed", "classification": "watermark_source_down",
                    "error": str(e)[:500], "golden_link": url, "evidence": ""}
        except DouyinEnvError as e:
            return {"platform": platform, "status": "failed", "classification": "env",
                    "error": str(e)[:500], "golden_link": url, "evidence": ""}
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    return {"platform": platform, "status": "untested", "classification": "",
            "error": "金链接池为空：近期无该平台 ready 记录", "golden_link": "", "evidence": ""}


def _probe_ytdlp(pb: PbClient, platform: str, base_dir: str,
                 downloader: Callable[[str, str], DownloadResult] = download_video) -> dict:
    """yt-dlp 平台探针：全链路下载 → 写 probe_runs"""
    golden = list_golden_links(pb, platform)
    if not golden:
        return {"platform": platform, "status": "untested", "classification": "",
                "error": "金链接池为空：近期无该平台 ready 记录", "golden_link": "", "evidence": ""}

    for rec in golden:
        url = rec.get("original_url", "")
        workdir = tempfile.mkdtemp(dir=base_dir)
        try:
            result = downloader(url, workdir)
            _validate_result(result)
            return {"platform": platform, "status": "ok", "classification": "",
                    "error": "", "golden_link": url, "evidence": ""}
        except Exception as e:  # noqa: BLE001 - 统一分类
            classification = classify_ytdlp_error(e)
            if classification == "link_expired":
                LOG.info("%s 金链接失效，换下一条: %s", platform, url)
                continue
            return {"platform": platform, "status": "failed", "classification": classification,
                    "error": str(e)[:500], "golden_link": url, "evidence": ""}
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    return {"platform": platform, "status": "untested", "classification": "",
            "error": "金链接池为空：近期无该平台 ready 记录", "golden_link": "", "evidence": ""}


def _validate_result(result: DownloadResult) -> None:
    if not result.video_path or not os.path.isfile(result.video_path):
        raise DouyinParseError("复验未产生视频文件")
    if os.path.getsize(result.video_path) < 1024:
        raise DouyinParseError("复验文件过小，疑似非视频内容")


def write_result(pb: PbClient, result: dict) -> None:
    pb.create("probe_runs", {
        "platform": result["platform"],
        "status": result["status"],
        "classification": result["classification"],
        "error": result["error"][:500],
        "golden_link": result["golden_link"],
        "evidence": result["evidence"],
    })


def previous_status(pb: PbClient, platform: str) -> Optional[str]:
    """该平台最近一次探针状态；调用时机在写入本次结果之前，故即「上一次」"""
    try:
        items = pb.list_records(f"platform = '{platform}'", limit=1,
                                collection="probe_runs", sort="-created")
    except Exception as e:
        LOG.warning("查询上次探针结果失败: %s", e)
        return None
    return items[0].get("status") if items else None


def probe_platform(pb: PbClient, platform: str, base_dir: str,
                   session: Optional[requests.Session] = None) -> dict:
    if platform == "douyin":
        result = _probe_douyin(pb, platform, base_dir, session)
    else:
        result = _probe_ytdlp(pb, platform, base_dir)
    prev = previous_status(pb, platform)
    write_result(pb, result)
    LOG.info("%s 探针结果: %s%s", platform, result["status"],
             f" ({result['classification']})" if result["classification"] else "")
    from alert import maybe_alert  # 延迟导入，避免循环

    maybe_alert(pb, platform, result, prev)
    return result


def run(pb: PbClient, platforms, base_dir: str) -> list:
    results = []
    for platform in platforms:
        try:
            results.append(probe_platform(pb, platform, base_dir))
        except Exception as e:  # noqa: BLE001 - 单平台失败不影响其余，且如实计入结果
            LOG.error("%s 探针执行出错: %s", platform, e)
            results.append({"platform": platform, "status": "failed", "classification": "unknown",
                            "error": f"探针执行异常: {e}"[:500], "golden_link": "", "evidence": ""})
    return results


def any_failed(results: list) -> bool:
    """存在任一平台探针失败（供 cron/包装脚本取退出码）"""
    return any(r.get("status") == "failed" for r in results)


def main(argv: Optional[list] = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    pb_url = os.environ.get("PB_URL", "http://localhost:8090")
    email = os.environ.get("PB_ADMIN_EMAIL", "")
    password = os.environ.get("PB_ADMIN_PASSWORD", "")
    if not email or not password:
        LOG.error("缺少 PB_ADMIN_EMAIL / PB_ADMIN_PASSWORD 环境变量")
        raise SystemExit(1)
    args = argv if argv is not None else sys.argv[1:]
    cli_platforms = None
    if len(args) >= 2 and args[0] == "--platform":
        cli_platforms = tuple(p.strip() for p in args[1].split(",") if p.strip())
    platforms = cli_platforms or tuple(p.strip() for p in os.environ.get(
        "PROBE_PLATFORMS", ",".join(DEFAULT_PLATFORMS)).split(",") if p.strip())
    base_dir = os.environ.get("DOWNLOAD_DIR", tempfile.mkdtemp(prefix="homeshare-probe-"))
    os.makedirs(base_dir, exist_ok=True)

    pb = PbClient(pb_url)
    pb.login(email, password)
    results = run(pb, platforms, base_dir)
    if any_failed(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
