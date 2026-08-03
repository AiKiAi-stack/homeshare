"""douyin 免 cookie 下载器单测：纯函数 + mock 网络，不触网"""
import tempfile
import unittest
from unittest import mock

from douyin import (
    DouyinParseError,
    _extract_aweme_id,
    _without_watermark,
    download_douyin,
    is_douyin_url,
    parse_share_page,
    resolve_url,
)

SAMPLE_HTML = """<html><script id="RENDER_DATA">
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


class UrlDetectionTest(unittest.TestCase):
    def test_matches_douyin_hosts(self):
        self.assertTrue(is_douyin_url("https://v.douyin.com/CAn7bwEKkm0/"))
        self.assertTrue(is_douyin_url("https://www.douyin.com/video/123"))
        self.assertTrue(is_douyin_url("https://www.iesdouyin.com/share/video/123/"))
        self.assertFalse(is_douyin_url("https://www.bilibili.com/video/BV1xx"))
        self.assertFalse(is_douyin_url(""))

    def test_extract_aweme_id(self):
        self.assertEqual(_extract_aweme_id(
            "https://www.iesdouyin.com/share/video/7668563674060496218/?region=CN"),
            "7668563674060496218")
        self.assertEqual(_extract_aweme_id("https://www.douyin.com/video/123"), "123")
        self.assertIsNone(_extract_aweme_id("https://v.douyin.com/CAn7bwEKkm0/"))


class ParseSharePageTest(unittest.TestCase):
    def test_parses_video_info(self):
        info = parse_share_page(SAMPLE_HTML)
        self.assertEqual(info["title"], "#颠勺")
        self.assertEqual(info["play_urls"], ["https://aweme.snssdk.com/aweme/v1/playwm/?video_id=abc"])
        self.assertEqual(info["cover_urls"], ["https://p3.douyinpic.com/cover.jpg"])

    def test_no_router_data_raises(self):
        with self.assertRaises(DouyinParseError):
            parse_share_page("<html>no data</html>")

    def test_empty_item_list_raises(self):
        html = ('<script>window._ROUTER_DATA = {"loaderData": {"x": '
                '{"videoInfoRes": {"item_list": []}}}}</script>')
        with self.assertRaises(DouyinParseError):
            parse_share_page(html)

    def test_duplicate_urls_deduped(self):
        html = ('<script>window._ROUTER_DATA = {"loaderData": {"x": {"videoInfoRes": '
                '{"item_list": [{"video": {"play_addr": {"url_list": ["u1", "u1", "u2"]}}}]}}}}'
                '</script>')
        info = parse_share_page(html)
        self.assertEqual(info["play_urls"], ["u1", "u2"])

    def test_without_watermark_rewrites_playwm(self):
        self.assertEqual(_without_watermark(
            "https://aweme.snssdk.com/aweme/v1/playwm/?x=1"),
            "https://aweme.snssdk.com/aweme/v1/play/?x=1")
        self.assertEqual(_without_watermark("https://x/y.mp4"), "https://x/y.mp4")


class ResolveUrlTest(unittest.TestCase):
    def test_follows_redirect_to_share_page(self):
        sess = mock.Mock()
        sess.get.return_value = mock.Mock(
            url="https://www.iesdouyin.com/share/video/7668563674060496218/?region=CN")
        url = resolve_url("https://v.douyin.com/CAn7bwEKkm0/", sess)
        self.assertIn("iesdouyin.com/share/video/7668563674060496218", url)


class DownloadDouyinTest(unittest.TestCase):
    def _session(self, video_bytes=b"v" * 2048, thumb_bytes=b"fake-thumb"):
        sess = mock.Mock()
        resp = mock.MagicMock()
        resp.url = "https://www.iesdouyin.com/share/video/123/?region=CN"
        resp.text = SAMPLE_HTML
        resp.raise_for_status = mock.Mock()
        resp.iter_content = mock.Mock(return_value=[video_bytes])
        resp.__enter__ = mock.Mock(return_value=resp)
        resp.__exit__ = mock.Mock(return_value=False)
        sess.get.return_value = resp
        return sess

    def test_downloads_video_and_thumb(self):
        d = tempfile.mkdtemp()
        result = download_douyin("https://v.douyin.com/x/", d, session=self._session())
        self.assertEqual(result.title, "#颠勺")
        self.assertTrue(result.video_path.endswith(".mp4"))
        self.assertTrue(result.thumb_path.endswith(".jpg"))

    def test_too_small_file_raises_parse_error(self):
        d = tempfile.mkdtemp()
        with self.assertRaises(DouyinParseError):
            download_douyin("https://v.douyin.com/x/", d,
                            session=self._session(video_bytes=b"tiny"))


if __name__ == "__main__":
    unittest.main()
