#!/usr/bin/env python3
"""
COROS Health - 首次配置向导

创建配置文件 ~/.config/coros/config.json
"""
import json
import os
import sys

CONFIG_DIR = os.path.expanduser("~/.config/coros")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")


def main():
    print("=" * 40)
    print("  COROS Health 数据查询工具 - 配置向导")
    print("=" * 40)
    print()

    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            existing = json.load(f)
        print(f"已存在配置文件: {CONFIG_FILE}")
        print(f"  手机号: {existing.get('phone', '未设置')}")
        print(f"  邮箱:   {existing.get('email', '未设置')}")
        overwrite = input("\n是否覆盖? (y/N): ").strip().lower()
        if overwrite != "y":
            print("已取消。")
            return

    print()
    print("请填写 COROS 账号信息：")
    print()

    phone = input("手机号 (Web API 登录用): ").strip()
    email = input("邮箱 (Mobile API 登录用，必须): ").strip()
    password = input("密码: ").strip()

    if not email or not password:
        print("❌ 邮箱和密码不能为空")
        sys.exit(1)

    if not phone:
        print("⚠️ 未填写手机号，Web API (HRV/体能) 将不可用")
        print("  你可以稍后在配置文件中补充。")

    config = {
        "phone": phone,
        "email": email,
        "password": password,
    }

    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    os.chmod(CONFIG_FILE, 0o600)

    print()
    print(f"✅ 配置已保存到: {CONFIG_FILE}")
    print()
    print("接下来可以测试:")
    print(f"  python3 scripts/coros_query.py summary   # Web API (HRV)")
    print(f"  python3 scripts/coros_sleep.py           # Mobile API (睡眠阶段)")


if __name__ == "__main__":
    main()
