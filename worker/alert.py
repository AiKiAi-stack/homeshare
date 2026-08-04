"""探针报警邮件（ADR-0001：状态翻转才发，持续红不轰炸）

- should_alert：绿→红发报警；红→绿发恢复；其余（含 untested 中性态）不触发
- compose_email / send_email 可独立 mock 单测；未配置 SMTP 时静默跳过
"""
import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Optional

LOG = logging.getLogger("homeshare-worker")

STATUS_OK = "ok"
STATUS_FAILED = "failed"

EVIDENCE_IN_MAIL = 1500


def should_alert(prev_status: Optional[str], cur_status: str) -> Optional[str]:
    """返回 None（不触发）| 'alert'（绿→红）| 'recover'（红→绿）"""
    if prev_status == STATUS_OK and cur_status == STATUS_FAILED:
        return "alert"
    if prev_status == STATUS_FAILED and cur_status == STATUS_OK:
        return "recover"
    return None


def email_config() -> Optional[dict]:
    host = os.environ.get("SMTP_HOST", "")
    if not host:
        return None
    port = int(os.environ.get("SMTP_PORT", "465"))
    user = os.environ.get("SMTP_USER", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    to = [a.strip() for a in os.environ.get("ALERT_TO", "").split(",") if a.strip()]
    if not to:
        LOG.warning("SMTP_HOST 已配置但 ALERT_TO 为空，跳过邮件")
        return None
    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "from": os.environ.get("SMTP_FROM", user),
        "to": to,
    }


def compose_email(platform: str, result: dict, transition: str,
                  evidence_limit: int = EVIDENCE_IN_MAIL) -> dict:
    """组装 {subject, body, evidence}；evidence 截断防超长，作为 HTML 附件附上"""
    state = f"{result['status']} ({result['classification']})" if result.get("classification") \
        else result.get("status", "")
    if transition == "alert":
        subject = f"[homeshare] {platform} 解析链路异常：{result.get('classification', '')}"
    else:
        subject = f"[homeshare] {platform} 解析链路已恢复"
    body = (
        f"平台: {platform}\n"
        f"状态: {state}\n"
        f"链接: {result.get('golden_link', '')}\n"
        f"错误: {result.get('error', '')}\n"
    )
    evidence = result.get("evidence", "")
    if evidence:
        body += f"\n证据已作为 HTML 附件（evidence.html，前 {evidence_limit} 字符）。\n"
        evidence = evidence[:evidence_limit]
    return {"subject": subject, "body": body, "evidence": evidence}


def send_email(subject: str, body: str, evidence: str = "") -> bool:
    """发送邮件；返回是否成功。smtplib 类在调用时解析，便于 mock.patch"""
    cfg = email_config()
    if not cfg:
        LOG.info("SMTP 未配置，跳过邮件: %s", subject)
        return False
    msg = EmailMessage()
    msg["From"] = cfg["from"]
    msg["To"] = ", ".join(cfg["to"])
    msg["Subject"] = subject
    msg.set_content(body)
    if evidence:
        msg.add_attachment(evidence, maintype="text", subtype="html", filename="evidence.html")
    try:
        if cfg["port"] == 465:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=20) as s:
                if cfg["user"]:
                    s.login(cfg["user"], cfg["password"])
                s.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=20) as s:
                s.starttls()
                if cfg["user"]:
                    s.login(cfg["user"], cfg["password"])
                s.send_message(msg)
        return True
    except Exception as e:  # noqa: BLE001 - 邮件失败不阻塞探针
        LOG.error("邮件发送失败: %s", e)
        return False


def maybe_alert(pb, platform: str, result: dict, prev_status: Optional[str]) -> Optional[str]:
    """写记录后调用：与上次状态比较，翻转则发邮件；返回触发类型或 None"""
    transition = should_alert(prev_status, result["status"])
    if not transition:
        return None
    mail = compose_email(platform, result, transition)
    send_email(mail["subject"], mail["body"], mail.get("evidence", ""))
    LOG.info("%s 翻转 %s → 邮件: %s", platform, transition, mail["subject"])
    return transition
