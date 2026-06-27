#!/usr/bin/env python3
"""
COROS Web API - HRV / 体能 / 训练数据查询

用法:
  python3 coros_query.py              # 全部数据
  python3 coros_query.py hrv          # 仅 HRV
  python3 coros_query.py sleep        # 仅睡眠概要
  python3 coros_query.py fitness      # 仅体能
  python3 coros_query.py summary      # 简要摘要（适合定时任务）

配置: ~/.config/coros/config.json
"""
import hashlib
import json
import os
import sys
from datetime import datetime

try:
    import httpx
except ImportError:
    os.system("pip3 install httpx -q")
    import httpx

CONFIG_DIR = os.path.expanduser("~/.config/coros")
TOKEN_FILE = os.path.join(CONFIG_DIR, "token_web.json")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
BASE_URL = "https://teamcnapi.coros.com"
UA = "okhttp/4.9.3"


def load_user_config():
    """加载用户配置"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 配置文件不存在: {CONFIG_FILE}")
        print("请先运行: python3 setup.py")
        sys.exit(1)
    with open(CONFIG_FILE) as f:
        return json.load(f)


def load_token():
    """加载保存的 token"""
    if not os.path.exists(TOKEN_FILE):
        return None
    with open(TOKEN_FILE) as f:
        return json.load(f)


def save_token(data):
    """保存 token"""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(TOKEN_FILE, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.chmod(TOKEN_FILE, 0o600)


def login(account, password, account_type=1):
    """登录获取 token (Web API)"""
    url = f"{BASE_URL}/account/login"
    payload = {
        "account": account,
        "accountType": account_type,
        "clientType": 1,
        "pwd": hashlib.md5(password.encode("utf-8")).hexdigest(),
    }
    headers = {"Content-Type": "application/json", "User-Agent": UA}
    resp = httpx.post(url, json=payload, headers=headers, timeout=30)
    data = resp.json()

    if data.get("result") != "0000":
        return None, data.get("message", "未知错误")

    d = data["data"]
    token_data = {
        "access_token": d["accessToken"],
        "account": account,
        "account_type": account_type,
        "userId": d.get("userId", ""),
        "nickname": d.get("nickname", ""),
        "maxHr": d.get("maxHr", 190),
        "rhr": d.get("rhr", 60),
        "timestamp": int(datetime.now().timestamp() * 1000),
    }
    save_token(token_data)
    return token_data, None


def api_get(endpoint, token):
    """调用 Web API"""
    headers = {
        "Content-Type": "application/json",
        "User-Agent": UA,
        "accessToken": token,
    }
    resp = httpx.get(f"{BASE_URL}{endpoint}", headers=headers, timeout=15)
    return resp.json()


def get_dashboard(token):
    """获取 dashboard 数据"""
    data = api_get("/dashboard/query", token)
    if data.get("result") == "1019":
        return None, "TOKEN_EXPIRED"
    if data.get("result") != "0000":
        return None, data.get("message", "未知错误")
    return data.get("data", {}), None


def format_hrv(summary):
    """格式化 HRV 数据"""
    hrv = summary.get("sleepHrvData", {})
    if not hrv:
        return "无 HRV 数据"

    lines = []
    today_hrv = hrv.get("avgSleepHrv")
    baseline = hrv.get("sleepHrvBase")

    if today_hrv and baseline:
        diff = today_hrv - baseline
        pct = round(diff / baseline * 100, 1)
        status = "↑ 高于基线" if diff > 0 else "↓ 低于基线" if diff < 0 else "= 持平"
        lines.append(f"今日 HRV: {today_hrv}ms  基线: {baseline}ms  ({status}, {pct:+.1f}%)")

    hrv_list = hrv.get("sleepHrvList", [])
    if hrv_list:
        lines.append(f"\n近7天趋势:")
        for item in hrv_list[-7:]:
            d = str(item.get("happenDay", ""))
            avg = item.get("avgSleepHrv", "N/A")
            base = item.get("sleepHrvBase", "N/A")
            date_str = f"{d[:4]}-{d[4:6]}-{d[6:]}" if len(d) == 8 else d
            lines.append(f"  {date_str}  HRV: {avg}ms  基线: {base}ms")

    return "\n".join(lines)


def format_fitness(summary):
    """格式化体能数据"""
    lines = []
    lines.append(f"有氧耐力: {summary.get('aerobicEnduranceScore', 'N/A')}")
    lines.append(f"无氧能力: {summary.get('anaerobicCapacityScore', 'N/A')}")
    lines.append(f"无氧耐力: {summary.get('anaerobicEnduranceScore', 'N/A')}")
    lines.append(f"最大心率: {summary.get('fitnessMaxHr', 'N/A')}")

    tl = summary.get("trainingLoad")
    if tl:
        lines.append(f"训练负荷: {tl}")

    ts = summary.get("trainingStatus")
    if ts:
        lines.append(f"训练状态: {ts}")

    frh = summary.get("fullRecoveryHours")
    if frh and frh > 0:
        lines.append(f"完全恢复: 还需 {frh} 小时")

    return "\n".join(lines)


def format_sleep(summary):
    """格式化睡眠概要 (Web API, 非详细阶段)"""
    sleep = summary.get("sleepData", {})
    if not sleep:
        return "无睡眠数据"

    lines = []
    mins = sleep.get("lastNightSleepMinutes")
    if mins:
        h, m = divmod(mins, 60)
        lines.append(f"昨晚睡眠: {h}小时{m}分钟")

    quality = sleep.get("sleepQuality")
    if quality:
        lines.append(f"睡眠质量: {quality}")

    return "\n".join(lines) if lines else "无睡眠数据"


def format_summary(summary, config):
    """简要摘要 (适合定时推送)"""
    hrv = summary.get("sleepHrvData", {})
    today_hrv = hrv.get("avgSleepHrv")
    baseline = hrv.get("sleepHrvBase")

    nickname = config.get("nickname", "")
    lines = [f"📊 {nickname} 今日健康数据"]
    lines.append(f"{'='*30}")

    if today_hrv and baseline:
        diff_pct = (today_hrv - baseline) / baseline * 100
        if diff_pct > 10:
            hrv_status = "🟢 HRV 高于基线，恢复良好"
        elif diff_pct > -10:
            hrv_status = "🟡 HRV 在基线附近"
        else:
            hrv_status = "🔴 HRV 低于基线，恢复不足"
        lines.append(f"{hrv_status}  ({today_hrv}ms / 基线{baseline}ms)")

    sleep = summary.get("sleepData", {})
    mins = sleep.get("lastNightSleepMinutes")
    if mins:
        h, m = divmod(mins, 60)
        lines.append(f"睡眠: {h}h{m}m")

    frh = summary.get("fullRecoveryHours")
    if frh and frh > 0:
        lines.append(f"完全恢复还需: {frh}h")

    if today_hrv and baseline:
        diff_pct = (today_hrv - baseline) / baseline * 100
        if diff_pct > 10 and (not mins or mins >= 420):
            lines.append("\n💪 建议: 可以进行高强度训练")
        elif diff_pct > -10:
            lines.append("\n🚶 建议: 中等强度训练或轻松跑")
        else:
            lines.append("\n😴 建议: 休息或轻度活动")

    return "\n".join(lines)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"

    config = load_user_config()
    token_data = load_token()

    if not token_data:
        print("⚠️ 未找到 token，正在登录...")
        token_data, err = login(config["phone"], config["password"])
        if err:
            print(f"❌ 登录失败: {err}")
            sys.exit(1)
        print(f"✅ 登录成功: {token_data.get('nickname', '')}")

    token = token_data.get("access_token")
    dashboard, err = get_dashboard(token)

    if err == "TOKEN_EXPIRED":
        print("⚠️ Token 已失效，重新登录...")
        token_data, err = login(config["phone"], config["password"])
        if err:
            print(f"❌ 重新登录失败: {err}")
            sys.exit(1)
        token = token_data["access_token"]
        dashboard, err = get_dashboard(token)

    if err:
        print(f"❌ 获取数据失败: {err}")
        sys.exit(1)

    summary = dashboard.get("summaryInfo", {})
    sport_count = dashboard.get("sportDataSummary", {}).get("count", 0)

    if mode == "hrv":
        print(format_hrv(summary))
    elif mode == "sleep":
        print(format_sleep(summary))
    elif mode == "fitness":
        print(format_fitness(summary))
    elif mode == "summary":
        print(format_summary(summary, token_data))
    else:
        print(f"=== COROS 健康数据 ({token_data.get('nickname', '')}) ===\n")
        print("【HRV】")
        print(format_hrv(summary))
        print(f"\n【体能】")
        print(format_fitness(summary))
        print(f"\n【睡眠概要】")
        print(format_sleep(summary))
        print(f"\n运动记录总数: {sport_count}")


if __name__ == "__main__":
    main()
