---
name: coros-health
description: |
  查询 COROS（高驰）手表健康数据：HRV、睡眠阶段、体能评分、训练负荷。
  当用户问"HRV多少""昨晚睡怎么样""今天能跑步吗""恢复情况"时加载此技能。
  支持手动查询和定时任务自动推送。
tags: [coros, hrv, sleep, health, wearable, fitness, training]
category: health
---

# COROS 健康数据查询

## 双通道 API 架构（关键）

COROS 使用**两套完全独立的 API**：

| API | 域名 | 数据 | 登录方式 |
|-----|------|------|----------|
| Web API | `teamcnapi.coros.com` | HRV、体能评分、训练负荷 | MD5(密码) + 手机号 |
| Mobile API | `apicn.coros.com` | 睡眠阶段（深睡/浅睡/REM）、睡眠心率 | AES加密 + 邮箱 |

两套 API 的 token **不互通**，必须分别登录。

## 核心脚本

### Web API - `scripts/coros_query.py`

```bash
python3 scripts/coros_query.py           # 全部数据
python3 scripts/coros_query.py hrv       # 仅 HRV
python3 scripts/coros_query.py fitness   # 仅体能
python3 scripts/coros_query.py summary   # 简要摘要
```

### Mobile API - `scripts/coros_sleep.py`

```bash
python3 scripts/coros_sleep.py           # 今天
python3 scripts/coros_sleep.py 20260627  # 指定日期
```

**依赖**: `pip3 install pycryptodome httpx`

## 配置

配置文件: `~/.config/coros/config.json`

```json
{
  "phone": "手机号 (Web API)",
  "email": "邮箱 (Mobile API 必须)",
  "password": "密码"
}
```

运行 `python3 scripts/setup.py` 创建配置。

## 关键 Pitfall

1. **登录和查询必须在同一脚本中完成** — COROS 登录会立即作废旧 token
2. **Mobile API 必须用邮箱 + AES 加密** — 不是简单的 MD5
3. **Termux 用 pycryptodome** — 不要用 cryptography（需 Rust）
4. **REM 字段叫 eyeTime** — 不是 remTime
5. **happenDay 是整数** — 用前先 str() 转换

## 训练决策参考

| HRV vs 基线 | 建议 |
|---|---|
| > +10% | 高强度训练 |
| -10% ~ +10% | 中等强度 |
| < -10% | 休息或轻度活动 |
| < -20% | 强制休息 |
