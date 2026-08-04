"""worker 核心逻辑单测：状态机与异常分类（mock 掉 HTTP 与 yt-dlp）"""
import os
import tempfile
import unittest
from unittest import mock

import worker
from worker import PbClient, process_record


class FakePb:
    """记录所有 update 调用，便于断言状态机"""

    def __init__(self):
        self.updates = []
        self.results = {}
        self.cookies = {}

    def update(self, record_id, fields, files=None):
        self.updates.append({"id": record_id, "fields": fields, "files": files})

    def list_records(self, filter_expr, limit=50):
        return self.results.get(filter_expr, [])

    def get_platform_cookie(self, platform):
        return self.cookies.get(platform)


class ProcessRecordTest(unittest.TestCase):
    def _make_media(self):
        d = tempfile.mkdtemp()
        v = os.path.join(d, "abc.mp4")
        t = os.path.join(d, "abc.jpg")
        with open(v, "wb") as f:
            f.write(b"video")
        with open(t, "wb") as f:
            f.write(b"img")
        return d, v, t

    def test_success_flow(self):
        """pending -> downloading -> ready，携带视频/封面/标题"""
        pb = FakePb()
        d, v, t = self._make_media()

        def fake_download(url, workdir, cookie=None):
            return worker.DownloadResult(title="测试视频", video_path=v, thumb_path=t)

        process_record(pb, {"id": "rec1", "original_url": "https://v.douyin.com/x/"}, d, fake_download)

        statuses = [u["fields"]["status"] for u in pb.updates]
        self.assertEqual(statuses, ["downloading", "ready"])
        last = pb.updates[-1]
        self.assertEqual(last["fields"]["title"], "测试视频")
        files = dict(last["files"])
        self.assertIn("video_file", files)
        self.assertIn("poster", files)

    def test_download_failure_degrades_to_link_only(self):
        """解析/下载失败 -> link_only + error（决策 §2 永久兜底）"""
        pb = FakePb()

        def fake_download(url, workdir, cookie=None):
            raise RuntimeError("yt-dlp: unsupported url")

        process_record(pb, {"id": "rec1", "original_url": "https://v.douyin.com/x/"}, "/tmp", fake_download)

        statuses = [u["fields"]["status"] for u in pb.updates]
        self.assertEqual(statuses, ["downloading", "link_only"])
        self.assertIn("unsupported url", pb.updates[-1]["fields"]["error"])

    def test_env_error_marks_failed_not_link_only(self):
        """服务器环境错误（如缺 ffmpeg）应标记 failed 而非 link_only（链接本身没问题）"""
        pb = FakePb()

        def fake_download(url, workdir, cookie=None):
            raise RuntimeError("ERROR: You have requested merging of multiple formats "
                               "but ffmpeg is not installed.")

        process_record(pb, {"id": "rec1", "original_url": "https://www.bilibili.com/video/x/"}, "/tmp", fake_download)

        statuses = [u["fields"]["status"] for u in pb.updates]
        self.assertEqual(statuses, ["downloading", "failed"])
        self.assertIn("ffmpeg", pb.updates[-1]["fields"]["error"])

    def test_upload_failure_marks_failed(self):
        """文件上传失败 -> failed，不降级 link_only（可区分排查）"""
        pb = FakePb()
        pb.update = mock.Mock(side_effect=[None, None])  # downloading OK
        d, v, t = self._make_media()

        def fake_download(url, workdir, cookie=None):
            return worker.DownloadResult(title="t", video_path=v, thumb_path=None)

        real_update = pb.update
        calls = []

        def flaky(record_id, fields, files=None):
            calls.append((record_id, dict(fields), files))
            if fields.get("status") == worker.STATUS_READY:
                raise RuntimeError("connection reset")
            return None

        pb.update = flaky
        process_record(pb, {"id": "rec1", "original_url": "https://v.douyin.com/x/"}, d, fake_download)

        self.assertEqual(calls[0][1]["status"], "downloading")
        self.assertEqual(calls[2][1]["status"], "failed")
        self.assertIn("上传失败", calls[2][1]["error"])


class RetryTest(unittest.TestCase):
    def test_succeeds_after_transient_failures(self):
        """瞬时错误重试后成功"""
        calls = []

        def flaky(url, workdir, cookie=None):
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError("connection reset by peer")
            return worker.DownloadResult(title="ok", video_path="/tmp/v.mp4")

        result = worker.download_with_retry("https://x", "/tmp",
                                            max_retries=3, delay=0.1,
                                            downloader=flaky, sleep=lambda _: None)
        self.assertEqual(result.title, "ok")
        self.assertEqual(len(calls), 3)

    def test_definitive_parse_failure_no_retry(self):
        """确定解析失败（Unsupported URL）不重试，直接抛"""
        calls = []

        def fail(url, workdir, cookie=None):
            calls.append(1)
            raise RuntimeError("Unsupported URL: https://x")

        with self.assertRaises(RuntimeError):
            worker.download_with_retry("https://x", "/tmp", max_retries=3,
                                       downloader=fail, sleep=lambda _: None)
        self.assertEqual(len(calls), 1)

    def test_env_error_no_retry(self):
        """环境错误（ffmpeg 缺失）不重试，直接抛（重试无意义）"""
        calls = []

        def fail(url, workdir, cookie=None):
            calls.append(1)
            raise RuntimeError("ffmpeg is not installed")

        with self.assertRaises(RuntimeError):
            worker.download_with_retry("https://x", "/tmp", max_retries=3,
                                       downloader=fail, sleep=lambda _: None)
        self.assertEqual(len(calls), 1)

    def test_transient_failure_exhausted_raises(self):
        """瞬时错误重试耗尽后抛出"""
        def fail(url, workdir, cookie=None):
            raise RuntimeError("timeout")

        with self.assertRaises(RuntimeError):
            worker.download_with_retry("https://x", "/tmp", max_retries=2,
                                       downloader=fail, sleep=lambda _: None)

    def test_classification(self):
        self.assertTrue(worker.is_definitive_parse_failure(
            RuntimeError("Unsupported URL: https://v.douyin.com/x")))
        self.assertTrue(worker.is_definitive_parse_failure(
            RuntimeError("no video formats found")))
        self.assertFalse(worker.is_definitive_parse_failure(
            RuntimeError("connection reset")))


class ProcessPendingTest(unittest.TestCase):
    def _pending(self, *ids):
        return [{"id": i, "original_url": f"https://v.douyin.com/{i}/"} for i in ids]

    def _real_video(self):
        d = tempfile.mkdtemp()
        v = os.path.join(d, "x.mp4")
        with open(v, "wb") as f:
            f.write(b"video")
        return v

    def test_processes_all_pending(self):
        """轮询循环：处理全部 pending 记录并返回 True"""
        pb = FakePb()
        pb.results["status = 'pending'"] = self._pending("r1", "r2")
        v = self._real_video()

        def fake(url, workdir, cookie=None):
            return worker.DownloadResult(title="t", video_path=v)

        with mock.patch.object(worker, "process_record",
                               wraps=worker.process_record) as pr:
            remaining = worker.process_pending(pb, "/tmp", downloader=fake)
        self.assertTrue(remaining)
        self.assertEqual([u["fields"]["status"] for u in pb.updates],
                         ["downloading", "ready", "downloading", "ready"])
        self.assertEqual(pr.call_count, 2)

    def test_no_pending_returns_false(self):
        pb = FakePb()
        pb.results["status = 'pending'"] = []
        self.assertFalse(worker.process_pending(pb, "/tmp"))

    def test_one_failure_does_not_stop_others(self):
        """单条处理异常不影响其余记录（循环容错）"""
        pb = FakePb()
        pb.results["status = 'pending'"] = self._pending("bad", "good")
        v = self._real_video()

        def flaky(url, workdir, cookie=None):
            if "bad" in url:
                raise RuntimeError("boom")
            return worker.DownloadResult(title="ok", video_path=v)

        remaining = worker.process_pending(pb, "/tmp", downloader=flaky)
        self.assertTrue(remaining)
        # bad -> link_only，good -> ready
        by_id = {u["id"]: u["fields"]["status"] for u in pb.updates}
        self.assertEqual(by_id["bad"], "link_only")
        self.assertEqual(by_id["good"], "ready")


class ResetStaleTest(unittest.TestCase):
    def test_resets_stale_downloading(self):
        pb = FakePb()
        pb.results['status = \'downloading\''] = [
            {"id": "stale1", "original_url": "https://x"},
            {"id": "stale2", "original_url": "https://y"},
        ]
        worker._reset_stale(pb)
        self.assertEqual([u["fields"]["status"] for u in pb.updates],
                         ["pending", "pending"])


class PbClientTest(unittest.TestCase):
    def test_login_sets_token(self):
        sess = mock.Mock()
        sess.post.return_value = mock.Mock(raise_for_status=lambda: None,
                                           json=lambda: {"token": "tok"})
        pb = PbClient("http://pb", session=sess)
        pb.login("a@b.c", "pw")
        self.assertEqual(pb.token, "tok")
        sess.post.assert_called_once_with(
            "http://pb/api/collections/_superusers/auth-with-password",
            json={"identity": "a@b.c", "password": "pw"}, timeout=30)

    def test_update_with_files_uses_multipart(self):
        sess = mock.Mock()
        sess.patch.return_value = mock.Mock(raise_for_status=lambda: None)
        pb = PbClient("http://pb", session=sess)
        pb.token = "tok"
        pb.update("r1", {"status": "ready"}, {"video_file": ("v.mp4", b"data", "video/mp4")})
        _, kwargs = sess.patch.call_args
        self.assertEqual(kwargs["data"]["status"], "ready")
        self.assertIn("video_file", kwargs["files"])
        self.assertEqual(kwargs["headers"]["Authorization"], "tok")


class PickFileTest(unittest.TestCase):
    def test_picks_video_by_priority(self):
        d = tempfile.mkdtemp()
        for name in ("abc.webm", "abc.mp4"):
            open(os.path.join(d, name), "w").close()
        self.assertTrue(worker._pick_file(d, "abc", worker.VIDEO_EXTS).endswith(".mp4"))


class CookiesTest(unittest.TestCase):
    def test_cookie_file_passed_to_ytdlp(self):
        """YTDLP_COOKIES 指向存在的文件时，opts 含 cookiefile（抖音反爬需要）"""
        d = tempfile.mkdtemp()
        cookie_file = os.path.join(d, "cookies.txt")
        with open(cookie_file, "w") as f:
            f.write("# Netscape HTTP Cookie File\n")
        with mock.patch.dict(os.environ, {"YTDLP_COOKIES": cookie_file}):
            opts = worker._build_ytdlp_opts(os.path.join(d, "dl"))
        self.assertEqual(opts.get("cookiefile"), cookie_file)

    def test_no_cookie_env_omits_option(self):
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {}, clear=True):
            opts = worker._build_ytdlp_opts(os.path.join(d, "dl"))
        self.assertNotIn("cookiefile", opts)

    def test_missing_cookie_file_ignored(self):
        """配置指向不存在的文件时静默忽略（不 crash）"""
        d = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"YTDLP_COOKIES": os.path.join(d, "nope.txt")}):
            opts = worker._build_ytdlp_opts(os.path.join(d, "dl"))
        self.assertNotIn("cookiefile", opts)


class NeedsCookieTest(unittest.TestCase):
    def test_identifies_cookie_errors(self):
        self.assertTrue(worker.is_needs_cookie(RuntimeError("Fresh cookies are needed")))
        self.assertTrue(worker.is_needs_cookie(RuntimeError("Please login to continue")))
        self.assertTrue(worker.is_needs_cookie(RuntimeError("HTTP Error 403: Forbidden")))
        self.assertTrue(worker.is_needs_cookie(RuntimeError("请先登录后观看")))
        self.assertFalse(worker.is_needs_cookie(RuntimeError("Unsupported URL")))
        self.assertFalse(worker.is_needs_cookie(RuntimeError("ffmpeg is not installed")))


class CookieOptsTest(unittest.TestCase):
    def test_opts_inject_cookie_header(self):
        opts = worker._build_ytdlp_opts("/tmp", cookie="SESS=abc")
        self.assertEqual(opts["http_headers"], {"Cookie": "SESS=abc"})

    def test_opts_without_cookie_no_header(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            opts = worker._build_ytdlp_opts("/tmp")
        self.assertNotIn("http_headers", opts)
        self.assertNotIn("cookiefile", opts)


class ProcessCookieTest(unittest.TestCase):
    def test_cookie_fetched_and_passed_to_downloader(self):
        pb = FakePb()
        pb.cookies["bilibili"] = "SESS=abc"
        seen = {}

        def fake(url, workdir, cookie=None):
            seen["cookie"] = cookie
            raise RuntimeError("Unsupported URL")

        process_record(pb, {"id": "r", "original_url": "https://www.bilibili.com/video/x/"},
                       "/tmp", fake)
        self.assertEqual(seen["cookie"], "SESS=abc")
        self.assertEqual(pb.updates[-1]["fields"]["status"], "link_only")

    def test_needs_cookie_sets_clear_message(self):
        pb = FakePb()

        def fake(url, workdir, cookie=None):
            raise RuntimeError("Fresh cookies are needed")

        process_record(pb, {"id": "r", "original_url": "https://www.bilibili.com/video/x/"},
                       "/tmp", fake)
        self.assertEqual(pb.updates[-1]["fields"]["status"], "link_only")
        self.assertIn("需配置平台 cookie", pb.updates[-1]["fields"]["error"])


if __name__ == "__main__":
    unittest.main()
