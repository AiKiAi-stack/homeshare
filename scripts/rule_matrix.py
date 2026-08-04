#!/usr/bin/env python3
"""contents 权限规则矩阵（自包含：创建用户 + 全量断言）

环境变量：
  PB_BASE_URL            默认 http://127.0.0.1:8090
  PB_SUPERUSER_EMAIL     默认 admin@test.local
  PB_SUPERUSER_PASSWORD  默认 testpass123
"""
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("PB_BASE_URL", "http://127.0.0.1:8090")
SU_EMAIL = os.environ.get("PB_SUPERUSER_EMAIL", "admin@test.local")
SU_PASSWORD = os.environ.get("PB_SUPERUSER_PASSWORD", "testpass123")
PASS = []


def req(method, path, body=None, token=None):
    r = urllib.request.Request(BASE + path, method=method)
    r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", token)
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(r, data) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:200]


def auth(coll, identity, password):
    s, b = req("POST", f"/api/collections/{coll}/auth-with-password",
               {"identity": identity, "password": password})
    assert s == 200, f"auth failed: {s} {b}"
    return b["token"]


def check(name, actual, expected):
    ok = actual == expected
    PASS.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: got {actual}, want {expected}")


def main():
    # 创建两个测试用户
    for u in ["alice@test.local", "bob@test.local"]:
        s, b = req("POST", "/api/collections/users/records",
                   {"email": u, "password": "userpass123",
                    "passwordConfirm": "userpass123"})
        if s != 200 and "already" not in str(b):
            raise SystemExit(f"创建用户失败 {u}: {s} {b}")

    su = auth("_superusers", SU_EMAIL, SU_PASSWORD)
    s, users = req("GET", "/api/collections/users/records?perPage=100", token=su)
    ids = {u["email"]: u["id"] for u in users["items"]}
    ta = auth("users", "alice@test.local", "userpass123")
    tb = auth("users", "bob@test.local", "userpass123")

    # 1 匿名读
    s, _ = req("GET", "/api/collections/contents/records")
    check("匿名读 feed", s, 200)

    # 2 匿名写
    s, _ = req("POST", "/api/collections/contents/records",
               {"type": "video", "source": "douyin",
                "original_url": "https://v.douyin.com/an/", "status": "pending"})
    check("匿名写拒绝", s, 400)

    # 3 登录用户创建（带自身 id）
    s, b = req("POST", "/api/collections/contents/records",
               {"type": "video", "source": "douyin",
                "original_url": "https://v.douyin.com/a/", "status": "pending",
                "submitted_by": ids["alice@test.local"]}, token=ta)
    check("alice 创建(自身归属)", s, 200)
    rec_id = b.get("id") if not isinstance(b, str) else None

    # 4 归属伪造
    s, _ = req("POST", "/api/collections/contents/records",
               {"type": "video", "source": "douyin",
                "original_url": "https://v.douyin.com/forge/", "status": "pending",
                "submitted_by": ids["bob@test.local"]}, token=ta)
    check("alice 伪造 bob 归属拒绝", s, 400)

    # 5 bob 删 alice 的记录（PocketBase 对无权访问返回 404 防枚举）
    s, _ = req("DELETE", f"/api/collections/contents/records/{rec_id}", token=tb)
    check("bob 删 alice 记录拒绝", s, 404)

    # 6 bob 改 alice 的记录
    s, _ = req("PATCH", f"/api/collections/contents/records/{rec_id}",
               {"status": "ready"}, token=tb)
    check("bob 改 alice 记录拒绝", s, 404)

    # 7 alice 删自己
    s, _ = req("DELETE", f"/api/collections/contents/records/{rec_id}", token=ta)
    check("alice 删自己", s, 204)

    # 8 superuser（worker 路径）更新用户创建的记录
    s, b = req("POST", "/api/collections/contents/records",
               {"type": "video", "source": "douyin",
                "original_url": "https://v.douyin.com/worker/", "status": "pending",
                "submitted_by": ids["alice@test.local"]}, token=ta)
    rec2 = b.get("id") if not isinstance(b, str) else None
    s, _ = req("PATCH", f"/api/collections/contents/records/{rec2}",
               {"status": "ready"}, token=su)
    check("superuser 更新状态(worker 路径)", s, 200)

    # 9 匿名读 probe_runs（家人看服务状态）
    s, _ = req("GET", "/api/collections/probe_runs/records")
    check("匿名读探针结果", s, 200)

    # 10 匿名写 probe_runs 拒绝（createRule=false）
    s, _ = req("POST", "/api/collections/probe_runs/records",
               {"platform": "douyin", "status": "ok"})
    check("匿名写探针结果拒绝", s, 400)

    # 11 登录用户（非 superuser）写 probe_runs 拒绝
    s, _ = req("POST", "/api/collections/probe_runs/records",
               {"platform": "douyin", "status": "ok"}, token=ta)
    check("普通用户写探针结果拒绝", s, 400)

    # 12 superuser（worker 探针路径）写 probe_runs
    s, _ = req("POST", "/api/collections/probe_runs/records",
               {"platform": "douyin", "status": "ok", "classification": "",
                "error": "", "golden_link": "", "evidence": ""}, token=su)
    check("superuser 写探针结果(探针路径)", s, 200)

    # 13 普通用户删/改探针结果拒绝
    s, b = req("GET", "/api/collections/probe_runs/records?perPage=1", token=su)
    pr = b.get("items", [{}])[0]
    pr_id = pr.get("id")
    s, _ = req("PATCH", f"/api/collections/probe_runs/records/{pr_id}",
               {"status": "failed"}, token=ta)
    check("普通用户改探针结果拒绝", s, 404)
    s, _ = req("DELETE", f"/api/collections/probe_runs/records/{pr_id}", token=ta)
    check("普通用户删探针结果拒绝", s, 404)

    # 14 匿名读 platform_cookies：listRule 需登录 → 空列表（cookie 值不泄露）
    s, b = req("GET", "/api/collections/platform_cookies/records")
    check("匿名读平台 cookie 列表为空", s, 200)
    if isinstance(b, dict):
        check("匿名读平台 cookie 无记录", len(b.get("items", [])), 0)

    # 15 匿名写 platform_cookies 拒绝
    s, _ = req("POST", "/api/collections/platform_cookies/records",
               {"platform": "bilibili", "cookie": "x=1"})
    check("匿名写平台 cookie 拒绝", s, 400)

    # 16 登录用户写 platform_cookies
    s, _ = req("POST", "/api/collections/platform_cookies/records",
               {"platform": "bilibili", "cookie": "SESS=abc"}, token=ta)
    check("登录用户写平台 cookie", s, 200)

    # 17 登录用户读 platform_cookies
    s, b = req("GET", "/api/collections/platform_cookies/records", token=ta)
    check("登录用户读平台 cookie", s, 200)
    if isinstance(b, dict) and b.get("items"):
        check("登录用户可见 cookie 记录", len(b["items"]), 1)

    # 18 普通用户删 platform_cookies 拒绝（deleteRule=superuser）
    s, b = req("GET", "/api/collections/platform_cookies/records?perPage=1", token=su)
    pc = b.get("items", [{}])[0]
    pc_id = pc.get("id")
    s, _ = req("DELETE", f"/api/collections/platform_cookies/records/{pc_id}", token=ta)
    check("普通用户删平台 cookie 拒绝", s, 404)

    # 19 superuser（worker 路径）读写 platform_cookies
    s, _ = req("GET", "/api/collections/platform_cookies/records?perPage=50", token=su)
    check("superuser 读平台 cookie(worker 路径)", s, 200)
    s, b = req("POST", "/api/collections/platform_cookies/records",
               {"platform": "xiaohongshu", "cookie": "X=1"}, token=su)
    check("superuser 写平台 cookie(worker 路径)", s, 200)

    print(f"\n{sum(PASS)}/{len(PASS)} passed")
    sys.exit(0 if all(PASS) else 1)


if __name__ == "__main__":
    main()
