"""报警邮件单测：纯函数 + mock smtplib，不真发邮件"""
import os
import unittest
from unittest import mock

from alert import compose_email, email_config, maybe_alert, send_email, should_alert


class ShouldAlertTest(unittest.TestCase):
    def test_ok_to_failed_is_alert(self):
        self.assertEqual(should_alert("ok", "failed"), "alert")

    def test_failed_to_ok_is_recover(self):
        self.assertEqual(should_alert("failed", "ok"), "recover")

    def test_continuous_failed_no_alert(self):
        self.assertIsNone(should_alert("failed", "failed"))

    def test_continuous_ok_no_alert(self):
        self.assertIsNone(should_alert("ok", "ok"))

    def test_cold_start_no_alert(self):
        self.assertIsNone(should_alert(None, "failed"))

    def test_untested_neutral(self):
        self.assertIsNone(should_alert("untested", "failed"))


class ComposeEmailTest(unittest.TestCase):
    def test_alert_includes_evidence_truncated(self):
        result = {"status": "failed", "classification": "parser_drift",
                  "golden_link": "https://v.douyin.com/x/", "error": "解析失败",
                  "evidence": "E" * 5000}
        mail = compose_email("douyin", result, "alert", evidence_limit=100)
        self.assertIn("解析链路异常", mail["subject"])
        self.assertIn("parser_drift", mail["body"])
        self.assertEqual(mail["body"].count("E"), 100)

    def test_recover_subject(self):
        result = {"status": "ok", "classification": "", "golden_link": "", "error": "",
                  "evidence": ""}
        mail = compose_email("douyin", result, "recover")
        self.assertIn("已恢复", mail["subject"])
        self.assertNotIn("证据", mail["body"])


class EmailConfigTest(unittest.TestCase):
    def test_no_host_returns_none(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(email_config())

    def test_host_without_alert_to_returns_none(self):
        with mock.patch.dict(os.environ, {"SMTP_HOST": "smtp.example.com", "ALERT_TO": ""},
                             clear=True):
            self.assertIsNone(email_config())

    def test_full_config(self):
        with mock.patch.dict(os.environ, {
            "SMTP_HOST": "smtp.example.com", "SMTP_PORT": "587", "SMTP_USER": "u@x.com",
            "SMTP_PASSWORD": "p", "ALERT_TO": "a@x.com,b@x.com"}, clear=True):
            cfg = email_config()
            self.assertEqual(cfg["to"], ["a@x.com", "b@x.com"])
            self.assertEqual(cfg["from"], "u@x.com")


class SendEmailTest(unittest.TestCase):
    def test_no_config_skips_silently(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            sent = send_email("s", "b")
        self.assertFalse(sent)

    def test_smtp_ssl_used_on_465(self):
        env = {"SMTP_HOST": "smtp.example.com", "SMTP_PORT": "465",
               "SMTP_USER": "u@x.com", "SMTP_PASSWORD": "p", "ALERT_TO": "a@x.com"}
        fake_smtp = mock.MagicMock()
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("alert.smtplib.SMTP_SSL", return_value=fake_smtp) as ssl, \
                mock.patch("alert.smtplib.SMTP", side_effect=AssertionError("unused")):
            ok = send_email("subj", "body")
        self.assertTrue(ok)
        ssl.assert_called_once_with("smtp.example.com", 465, timeout=20)

    def test_smtp_starttls_on_587(self):
        env = {"SMTP_HOST": "smtp.example.com", "SMTP_PORT": "587",
               "SMTP_USER": "u@x.com", "SMTP_PASSWORD": "p", "ALERT_TO": "a@x.com"}
        fake_smtp = mock.MagicMock()
        fake_smtp.__enter__.return_value = fake_smtp
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("alert.smtplib.SMTP", return_value=fake_smtp) as smtp, \
                mock.patch("alert.smtplib.SMTP_SSL", side_effect=AssertionError("unused")):
            ok = send_email("subj", "body")
        self.assertTrue(ok)
        fake_smtp.starttls.assert_called_once()


class MaybeAlertTest(unittest.TestCase):
    def test_flip_sends_mail(self):
        pb = mock.Mock()
        with mock.patch("probe.previous_status", return_value="ok"), \
                mock.patch("alert.send_email", return_value=True) as send:
            transition = maybe_alert(pb, "douyin",
                                     {"status": "failed", "classification": "parser_drift",
                                      "golden_link": "https://v.douyin.com/x/", "error": "",
                                      "evidence": ""})
        self.assertEqual(transition, "alert")
        send.assert_called_once()
        self.assertIn("解析链路异常", send.call_args[0][0])

    def test_no_flip_no_mail(self):
        pb = mock.Mock()
        with mock.patch("probe.previous_status", return_value="failed"), \
                mock.patch("alert.send_email") as send:
            transition = maybe_alert(pb, "douyin", {"status": "failed", "classification": "",
                                                    "golden_link": "", "error": "",
                                                    "evidence": ""})
        self.assertIsNone(transition)
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
