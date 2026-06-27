#!/usr/bin/env python3
"""
COROS Health - 一键查询 (Web + Mobile)

同时查询 HRV/体能 和 睡眠阶段，合并输出。
适合定时任务使用。

用法:
  python3 scripts/coros_all.py              # 今天的全部数据
  python3 scripts/coros_all.py 20260627     # 指定日期的睡眠
"""
import json
import os
import sys
from datetime import datetime

# 复用两个模块
from coros_query import load_user_config as load_web_config, login as web_login, \
    get_dashboard, format_hrv, format_fitness, load_token, save_token
from coros_sleep import mobile_login, get_sleep_data, format_sleep_data


def main():
    config = load_web_config()

    print("=" * 40)
    print("  COROS Health 综合报告")
    print("=" * 40)

    # === Web API: HRV + 体能 ===
    print("\n📡 Web API 数据:")
    print("-" * 30)

    token_data = load_token()
    if not token_data:
        token_data, err = web_login(config["phone"], config["password"])
        if err:
            print(f"❌ Web 登录失败: {err}")
        else:
            print(f"✅ Web 登录成功")

    if token_data:
        dashboard, err = get_dashboard(token_data["access_token"])
        if err == "TOKEN_EXPIRED":
            token_data, err = web_login(config["phone"], config["password"])
            if not err:
                dashboard, err = get_dashboard(token_data["access_token"])

        if not err:
            summary = dashboard.get("summaryInfo", {})
            print("\n【HRV】")
            print(format_hrv(summary))
            print("\n【体能】")
            print(format_fitness(summary))
        else:
            print(f"❌ Web API 查询失败: {err}")

    # === Mobile API: 睡眠阶段 ===
    print(f"\n📡 Mobile API 数据:")
    print("-" * 30)

    result, err = mobile_login(config["email"], config["password"])
    if err:
        print(f"❌ Mobile 登录失败: {err}")
    else:
        date = int(datetime.now().strftime("%Y%m%d"))
        if len(sys.argv) > 1:
            try:
                date = int(sys.argv[1])
            except ValueError:
                print(f"日期格式错误: {sys.argv[1]}")
                sys.exit(1)

        sleep_data, err = get_sleep_data(result["token"], date)
        if err:
            print(f"❌ 睡眠查询失败: {err}")
        else:
            print(f"\n【睡眠阶段 ({date})】")
            print(format_sleep_data(sleep_data))

    print(f"\n{'='*40}")


if __name__ == "__main__":
    main()
