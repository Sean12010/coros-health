#!/usr/bin/env python3
"""
COROS Mobile API - 睡眠阶段数据查询（深睡/浅睡/REM/清醒）

用法:
  python3 coros_sleep.py              # 今天的睡眠
  python3 coros_sleep.py 20260627     # 指定日期

配置: ~/.config/coros/config.json

依赖: pip3 install pycryptodome httpx
"""
import base64
import hashlib
import json
import os
import random
import sys
import time
from datetime import datetime

try:
    from Crypto.Cipher import AES
except ImportError:
    os.system("pip3 install pycryptodome -q")
    from Crypto.Cipher import AES

import httpx

# COROS Mobile API 配置
MOBILE_BASE_URL = "https://apicn.coros.com"
MOBILE_AES_IV = b"weloop3_2015_03#"  # 硬编码 IV (来自逆向工程)

# 用户配置
CONFIG_DIR = os.path.expanduser("~/.config/coros")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


def load_user_config():
    """加载用户配置"""
    if not os.path.exists(CONFIG_FILE):
        print(f"❌ 配置文件不存在: {CONFIG_FILE}")
        print("请先运行: python3 setup.py")
        sys.exit(1)
    with open(CONFIG_FILE) as f:
        return json.load(f)


def mobile_encrypt(plaintext, app_key):
    """
    Mobile API 加密函数
    算法: plaintext → XOR(appKey) → PKCS7-pad → AES-128-CBC → Base64

    参考: https://github.com/cygnusb/coros-mcp
    """
    key = app_key.encode("ascii")
    data = plaintext.encode("utf-8")

    # Step 1: XOR with appKey bytes cyclically
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

    # Step 2: PKCS7 pad to 16-byte boundary
    pad_len = 16 - (len(xored) % 16)
    padded = xored + bytes([pad_len] * pad_len)

    # Step 3: AES-128-CBC, key=appKey, IV=weloop3_2015_03#
    encryptor = AES.new(key, AES.MODE_CBC, MOBILE_AES_IV)
    ciphertext = encryptor.encrypt(padded)

    # Step 4: Base64
    return base64.b64encode(ciphertext).decode("ascii")


def mobile_login(account, password):
    """
    Mobile API 登录
    必须用邮箱 + accountType=2
    """
    app_key = str(random.randint(1_000_000_000_000_000, 9_999_999_999_999_999))

    # 先对密码做 MD5
    pwd_md5 = hashlib.md5(password.encode("utf-8")).hexdigest()

    payload = {
        "account": mobile_encrypt(account, app_key) + "\n",
        "accountType": 2,  # 2=邮箱, 1=手机号(Mobile API不支持)
        "appKey": app_key,
        "clientType": 1,
        "hasHrCalibrated": 0,
        "kbValidity": 0,
        "pwd": mobile_encrypt(pwd_md5, app_key) + "\n",
        "region": "460|Asia/Shanghai|CN",
        "skipValidation": False,
    }

    # 构建 yfheader (模拟 iOS 客户端)
    yfheader = json.dumps({
        "appVersion": 1125917087236096,
        "clientType": 1,
        "language": "zh-CN",
        "mobileName": "iPhone15,2,Apple",
        "timezone": 8,
        "versionCode": "404080400",
    }, separators=(",", ":"))

    headers = {
        "content-type": "application/json",
        "accept-encoding": "gzip",
        "user-agent": "okhttp/4.12.0",
        "request-time": str(int(time.time() * 1000)),
        "yfheader": yfheader,
    }

    login_endpoint = f"{MOBILE_BASE_URL}/coros/user/login"

    try:
        resp = httpx.post(login_endpoint, json=payload, headers=headers, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("result") == "0000":
                return {
                    "token": data["data"]["accessToken"],
                    "userId": data["data"].get("userId", ""),
                    "nickname": data["data"].get("nickname", ""),
                }, None
            else:
                return None, data.get("message", "登录失败")
        else:
            return None, f"HTTP {resp.status_code}"
    except Exception as e:
        return None, str(e)


def get_sleep_data(token, date=None):
    """
    获取睡眠阶段数据
    date: YYYYMMDD 整数格式，默认今天
    """
    if date is None:
        date = int(datetime.now().strftime("%Y%m%d"))

    sleep_payload = {
        "allDeviceSleep": 1,
        "dataType": [5],  # 5=睡眠数据
        "dataVersion": 0,
        "startTime": date,
        "endTime": date,
        "statisticType": 1,
    }

    headers = {
        "Content-Type": "application/json",
        "accesstoken": token,
    }

    resp = httpx.post(
        f"{MOBILE_BASE_URL}/coros/data/statistic/daily",
        params={"accessToken": token},
        json=sleep_payload,
        headers=headers,
        timeout=15
    )

    data = resp.json()
    if data.get("result") == "0000":
        return data.get("data", {}), None
    else:
        return None, data.get("message", "查询失败")


def format_sleep_data(sleep_data):
    """格式化睡眠阶段数据"""
    if not sleep_data:
        return "无睡眠数据"

    lines = []

    day_data_list = sleep_data.get("statisticData", {}).get("dayDataList", [])
    if not day_data_list:
        return "无睡眠记录"

    for day_data in day_data_list:
        sleep = day_data.get("sleepData", {})
        if not sleep:
            continue

        total_mins = sleep.get("totalSleepTime", 0)
        if total_mins:
            h, m = divmod(total_mins, 60)
            lines.append(f"总睡眠: {h}小时{m}分钟")

        deep_mins = sleep.get("deepTime", 0)
        light_mins = sleep.get("lightTime", 0)
        rem_mins = sleep.get("eyeTime", 0)  # eyeTime = REM
        awake_mins = sleep.get("wakeTime", 0)

        if deep_mins or light_mins or rem_mins:
            lines.append(f"深睡: {deep_mins}分钟")
            lines.append(f"浅睡: {light_mins}分钟")
            lines.append(f"REM: {rem_mins}分钟")
            if awake_mins:
                lines.append(f"清醒: {awake_mins}分钟")

        avg_hr = sleep.get("avgHeartRate")
        min_hr = sleep.get("minHeartRate")
        if avg_hr:
            lines.append(f"平均心率: {avg_hr}bpm")
        if min_hr:
            lines.append(f"最低心率: {min_hr}bpm")

    return "\n".join(lines) if lines else "无睡眠数据"


def main():
    config = load_user_config()
    email = config["email"]
    password = config["password"]

    print("正在登录 Mobile API...")
    result, err = mobile_login(email, password)
    if err:
        print(f"❌ 登录失败: {err}")
        sys.exit(1)

    token = result["token"]
    print(f"✅ 登录成功: {result['nickname']}")

    date = int(datetime.now().strftime("%Y%m%d"))
    if len(sys.argv) > 1:
        try:
            date = int(sys.argv[1])
        except ValueError:
            print(f"日期格式错误: {sys.argv[1]}，应为 YYYYMMDD")
            sys.exit(1)

    print(f"\n查询日期: {date}")
    sleep_data, err = get_sleep_data(token, date)

    if err:
        print(f"❌ 查询失败: {err}")
        sys.exit(1)

    print(f"\n{'='*30}")
    print(format_sleep_data(sleep_data))


if __name__ == "__main__":
    main()
