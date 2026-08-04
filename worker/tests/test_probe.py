"""探针单测：纯函数 + mock 网络，不触网"""
import os
import tempfile
import unittest
from unittest import mock

from probe import (
    _probe_douyin,
    _probe_ytdlp,
    any_failed,
    classify_douyin,
    classify_ytdlp_error,
    evidence_from_html,
    list_golden_links,
    main,
    platform_from_url,
    previous_status,
    run,
)
from douyin import DouyinParseError
from worker import DownloadResult

VALID_HTML = """<html><script id="RENDER_DATA">
window._ROUTER_DATA = {"loaderData": {"video_(id)/page": {
  "videoInfoRes": {"item_list": [{
    "desc": "#颠勺",
    "video": {
      "play_addr": {"url_list": ["https://aweme.snssdk.com/aweme/v1/playwm/?video_id=abc"]},
      "cover": {"url_list": ["https://p3.douyinpic.com/cover.jpg"]}
    }
  }]}
}}}
</script></html>"""


class PlatformFromUrlTest(unittest.TestCase):
    def test_maps_hosts(self):
        self.assertEqual(platform_from_url("https://v.douyin.com/CAn7/"), "douyin")
        self.assertEqual(platform_from_url("https://www.iesdouyin.com/share/video/1/"), "douyin")
        self.assertEqual(platform_from_url("https://www.xiaohongshu.com/x/"), "xiaohongshu")
        self.assertEqual(platform_from_url("https://xhslink.com/a/"), "xiaohongshu")
        self.assertEqual(platform_from_url("https://www.bilibili.com/video/BV1"), "bilibili")
        self.assertEqual(platform_from_url("https://b23.tv/x"), "bilibili")
        self.assertEqual(platform_from_url("https://xhslink.cn/o/x"), "xiaohongshu")
        self.assertEqual(platform_from_url("https://v.kuaishou.com/x"), "other")
        self.assertEqual(platform_from_url("https://weibo.com/x"), "other")


class ClassifyDouyinTest(unittest.TestCase):
    def test_404_is_link_expired(self):
        self.assertEqual(classify_douyin(404, "<html>404</html>"), "link_expired")

    def test_dead_marker_is_link_expired(self):
        self.assertEqual(classify_douyin(200, "<html>作品不存在</html>"), "link_expired")

    def test_403_is_anti_crawl(self):
        self.assertEqual(classify_douyin(403, ""), "anti_crawl")

    def test_captcha_marker_is_anti_crawl(self):
        self.assertEqual(classify_douyin(200, "<html>请输入验证码</html>"), "anti_crawl")

    def test_missing_structure_is_parser_drift(self):
        self.assertEqual(classify_douyin(200, "<html>no data</html>"), "parser_drift")

    def test_valid_page_proceeds(self):
        self.assertIsNone(classify_douyin(200, VALID_HTML))

    def test_valid_page_with_verify_script_proceeds(self):
        # 健康页 HTML 常含 verify/waf 字样脚本（独立 script 标签），解析成功即放行
        html = '<script>window.__webm_verify = "x";</script>' + VALID_HTML
        self.assertIsNone(classify_douyin(200, html))

    def test_server_error_is_env(self):
        self.assertEqual(classify_douyin(500, ""), "env")


class ClassifyYtdlpErrorTest(unittest.TestCase):
    def test_404_is_link_expired(self):
        self.assertEqual(classify_ytdlp_error(RuntimeError("HTTP Error 404: Not Found")),
                         "link_expired")

    def test_removed_is_link_expired(self):
        self.assertEqual(classify_ytdlp_error(RuntimeError("video unavailable")),
                         "link_expired")

    def test_unsupported_is_parser_drift(self):
        self.assertEqual(classify_ytdlp_error(RuntimeError("Unsupported URL")), "parser_drift")

    def test_ffmpeg_is_env(self):
        self.assertEqual(classify_ytdlp_error(RuntimeError("ffmpeg is not installed")), "env")

    def test_unknown_is_unknown(self):
        self.assertEqual(classify_ytdlp_error(RuntimeError("mysterious failure")), "unknown")


class EvidenceTest(unittest.TestCase):
    def test_extracts_router_data(self):
        ev = evidence_from_html(VALID_HTML)
        self.assertIn("loaderData", ev)
        self.assertNotIn("<script>", ev)

    def test_falls_back_to_html(self):
        ev = evidence_from_html("<html>plain</html>")
        self.assertIn("plain", ev)

    def test_empty(self):
        self.assertEqual(evidence_from_html(""), "")


class GoldenLinksTest(unittest.TestCase):
    def _pb(self, records):
        pb = mock.Mock()
        pb.list_records.return_value = records
        return pb

    def test_filters_by_platform_sorted_desc(self):
        # mock 模拟 PB 按 -created 返回（最新在前），探针过滤同平台并保序
        pb = self._pb([
            {"original_url": "https://v.douyin.com/new/", "created": "2026-08-02T00:00:00Z"},
            {"original_url": "https://www.bilibili.com/video/BV1", "created": "2026-08-02T00:00:00Z"},
            {"original_url": "https://v.douyin.com/old/", "created": "2026-08-01T00:00:00Z"},
        ])
        links = list_golden_links(pb, "douyin")
        self.assertEqual([r["original_url"] for r in links],
                         ["https://v.douyin.com/new/", "https://v.douyin.com/old/"])

    def test_empty_pool(self):
        pb = self._pb([])
        self.assertEqual(list_golden_links(pb, "douyin"), [])


class ProbeDouyinTest(unittest.TestCase):
    def _pb(self):
        pb = mock.Mock()
        pb.list_records.return_value = [
            {"original_url": "https://v.douyin.com/x/", "created": "2026-08-02T00:00:00Z"}]
        return pb

    def _session(self, status=200, html=VALID_HTML, url="https://www.iesdouyin.com/share/video/1/"):
        sess = mock.Mock()
        resp = mock.MagicMock()
        resp.status_code = status
        resp.text = html
        resp.url = url
        sess.get.return_value = resp
        return sess

    def _tmp(self):
        return tempfile.mkdtemp()

    def test_happy_path(self):
        pb = self._pb()
        with mock.patch("probe.download_douyin") as dl:
            dl.return_value = DownloadResult(video_path="/tmp/fake.mp4", title="t")
            with mock.patch("probe._validate_result"):
                result = _probe_douyin(pb, "douyin", self._tmp(), session=self._session())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["classification"], "")
        self.assertEqual(result["golden_link"], "https://v.douyin.com/x/")

    def test_link_expired_skips_to_next(self):
        pb = self._pb()
        pb.list_records.return_value = [
            {"original_url": "https://v.douyin.com/dead/", "created": "2026-08-01T00:00:00Z"},
            {"original_url": "https://v.douyin.com/alive/", "created": "2026-08-02T00:00:00Z"},
        ]
        # 第一条返回 404，第二条返回有效页
        def fake_get(url, **kw):
            return mock.MagicMock(status_code=404 if "dead" in url else 200,
                                  text="" if "dead" in url else VALID_HTML,
                                  url=url)
        sess = mock.Mock()
        sess.get.side_effect = fake_get
        with mock.patch("probe.download_douyin") as dl:
            dl.return_value = DownloadResult(video_path="/tmp/fake.mp4")
            with mock.patch("probe._validate_result"):
                result = _probe_douyin(pb, "douyin", self._tmp(), session=sess)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["golden_link"], "https://v.douyin.com/alive/")

    def test_all_expired(self):
        pb = self._pb()
        pb.list_records.return_value = [
            {"original_url": "https://v.douyin.com/dead/", "created": "2026-08-01T00:00:00Z"}]
        result = _probe_douyin(pb, "douyin", self._tmp(), session=self._session(status=404))
        self.assertEqual(result["status"], "untested")

    def test_drift_with_evidence(self):
        pb = self._pb()
        result = _probe_douyin(pb, "douyin", self._tmp(),
                               session=self._session(html="<html>no data</html>"))
        self.assertEqual(result["classification"], "parser_drift")
        self.assertIn("no data", result["evidence"])

    def test_watermark_download_failure(self):
        pb = self._pb()
        with mock.patch("probe.download_douyin",
                        side_effect=DouyinParseError("下载文件过小，疑似非视频内容")):
            result = _probe_douyin(pb, "douyin", self._tmp(), session=self._session())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["classification"], "watermark_source_down")

    def test_untested_when_no_golden(self):
        pb = mock.Mock()
        pb.list_records.return_value = []
        result = _probe_douyin(pb, "douyin", self._tmp())
        self.assertEqual(result["status"], "untested")


class ProbeYtdlpTest(unittest.TestCase):
    def test_happy_path(self):
        pb = mock.Mock()
        pb.list_records.return_value = [
            {"original_url": "https://www.bilibili.com/video/BV1", "created": "2026-08-02T00:00:00Z"}]
        tmp = tempfile.mkdtemp()
        big = os.path.join(tmp, "v.mp4")
        with open(big, "wb") as f:
            f.write(b"v" * 2048)
        downloader = mock.Mock(return_value=DownloadResult(video_path=big))
        result = _probe_ytdlp(pb, "bilibili", tmp, downloader=downloader)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["classification"], "")

    def test_link_expired_skips(self):
        pb = mock.Mock()
        pb.list_records.return_value = [
            {"original_url": "https://www.bilibili.com/video/BVdead", "created": "2026-08-01T00:00:00Z"},
            {"original_url": "https://www.bilibili.com/video/BValive", "created": "2026-08-02T00:00:00Z"},
        ]
        tmp = tempfile.mkdtemp()
        big = os.path.join(tmp, "v.mp4")
        with open(big, "wb") as f:
            f.write(b"v" * 2048)
        def downloader(url, wd):
            if "BVdead" in url:
                raise RuntimeError("HTTP Error 404: Not Found")
            return DownloadResult(video_path=big)
        result = _probe_ytdlp(pb, "bilibili", tmp, downloader=downloader)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["golden_link"], "https://www.bilibili.com/video/BValive")

    def test_untested_when_no_golden(self):
        pb = mock.Mock()
        pb.list_records.return_value = []
        result = _probe_ytdlp(pb, "bilibili", tempfile.mkdtemp())
        self.assertEqual(result["status"], "untested")


class PreviousStatusTest(unittest.TestCase):
    def test_returns_latest_status(self):
        pb = mock.Mock()
        pb.list_records.return_value = [{"status": "failed", "platform": "douyin"}]
        self.assertEqual(previous_status(pb, "douyin"), "failed")

    def test_no_history_returns_none(self):
        pb = mock.Mock()
        pb.list_records.return_value = []
        self.assertIsNone(previous_status(pb, "douyin"))


class AnyFailedTest(unittest.TestCase):
    def test_any_failed(self):
        self.assertTrue(any_failed([{"status": "ok"}, {"status": "failed"}]))
        self.assertFalse(any_failed([{"status": "ok"}, {"status": "untested"}]))
        self.assertFalse(any_failed([]))


class RunCrashTest(unittest.TestCase):
    def test_crash_recorded_as_failed(self):
        pb = mock.Mock()
        with mock.patch("probe.probe_platform", side_effect=RuntimeError("boom")):
            results = run(pb, ("douyin",), "/tmp")
        self.assertEqual(results[0]["status"], "failed")
        self.assertEqual(results[0]["classification"], "unknown")


class MainArgvTest(unittest.TestCase):
    def test_cli_platform_override(self):
        with mock.patch.dict(os.environ, {"PB_ADMIN_EMAIL": "a", "PB_ADMIN_PASSWORD": "p",
                                          "PROBE_PLATFORMS": "douyin"}, clear=False), \
                mock.patch("probe.PbClient"), mock.patch("probe.run") as run_mock, \
                mock.patch("probe.tempfile.mkdtemp", return_value="/tmp/x"):
            run_mock.return_value = [{"status": "ok"}]
            main(["--platform", "bilibili"])
        self.assertEqual(run_mock.call_args[0][1], ("bilibili",))

    def test_env_platform_default(self):
        with mock.patch.dict(os.environ, {"PB_ADMIN_EMAIL": "a", "PB_ADMIN_PASSWORD": "p",
                                          "PROBE_PLATFORMS": "douyin,bilibili"}, clear=False), \
                mock.patch("probe.PbClient"), mock.patch("probe.run") as run_mock:
            run_mock.return_value = [{"status": "ok"}]
            main([])
        self.assertEqual(run_mock.call_args[0][1], ("douyin", "bilibili"))


if __name__ == "__main__":
    unittest.main()
