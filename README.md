# COROS Health Data Query Tool

> 通过逆向工程 COROS 手表的 API，获取 HRV、睡眠阶段、体能评分等健康数据。

## 功能

| 数据 | 来源 API | 脚本 |
|------|----------|------|
| HRV（心率变异性）+ 7天趋势 | Web API | `coros_query.py` |
| 体能评分（有氧/无氧） | Web API | `coros_query.py` |
| 训练负荷 / 恢复时间 | Web API | `coros_query.py` |
| 睡眠阶段（深睡/浅睡/REM/清醒） | Mobile API | `coros_sleep.py` |
| 睡眠心率（平均/最低） | Mobile API | `coros_sleep.py` |

## 为什么需要两个脚本？

COROS 使用**两套完全独立的 API**，数据范围和认证方式都不同：

| | Web API | Mobile API |
|---|---|---|
| 域名 | `teamcnapi.coros.com` | `apicn.coros.com` |
| 登录方式 | 手机号 + MD5(密码) | 邮箱 + AES 加密 |
| 账号类型 | `accountType=1` | `accountType=2` |
| 独有数据 | HRV 趋势、体能评分 | 睡眠阶段详情 |

两套 API 的 token **不互通**，每次登录会**作废旧 token**。

## 快速开始

### 1. 安装依赖

```bash
pip3 install httpx pycryptodome
```

> ⚠️ **Termux 用户**: 必须用 `pycryptodome`（纯 C 实现），不要用 `cryptography`（需要 Rust 编译，在 Android 上会失败）。

### 2. 配置账号

运行配置向导：

```bash
python3 scripts/setup.py
```

会提示你输入：
- **手机号** — Web API 用（查 HRV、体能）
- **邮箱** — Mobile API 必须用（查睡眠阶段）
- **密码** — 两个 API 共用

配置保存在 `~/.config/coros/config.json`（权限 600）。

或者手动创建：

```bash
mkdir -p ~/.config/coros
cat > ~/.config/coros/config.json << 'EOF'
{
  "phone": "你的手机号",
  "email": "你的邮箱",
  "password": "你的密码"
}
EOF
chmod 600 ~/.config/coros/config.json
```

### 3. 测试

```bash
# Web API: 查看 HRV + 体能 + 睡眠概要
python3 scripts/coros_query.py summary

# Mobile API: 查看昨晚睡眠阶段
python3 scripts/coros_sleep.py

# 查看全部数据
python3 scripts/coros_query.py
```

## 详细用法

### coros_query.py (Web API)

```bash
python3 scripts/coros_query.py              # 全部数据
python3 scripts/coros_query.py hrv          # 仅 HRV
python3 scripts/coros_query.py sleep        # 仅睡眠概要
python3 scripts/coros_query.py fitness      # 仅体能
python3 scripts/coros_query.py summary      # 简要摘要 + 训练建议
```

### coros_sleep.py (Mobile API)

```bash
python3 scripts/coros_sleep.py              # 今天的睡眠
python3 scripts/coros_sleep.py 20260627     # 指定日期
```

## 输出示例

### summary 模式

```
📊 张三 今日健康数据
==============================
🔴 HRV 低于基线，恢复不足  (40ms / 基线50ms)
睡眠: 7h15m
完全恢复还需: 3h

😴 建议: 休息或轻度活动
```

### 睡眠阶段

```
总睡眠: 7小时15分钟
深睡: 80分钟
浅睡: 279分钟
REM: 76分钟
清醒: 84分钟
平均心率: 62bpm
最低心率: 41bpm
```

## 训练决策参考

| HRV vs 基线 | 建议 |
|---|---|
| > +10% | 高强度训练 |
| -10% ~ +10% | 中等强度 |
| < -10% | 休息或轻度活动 |
| < -20% | 强制休息 |

## 定时任务

用 cron 每天自动查询并推送到消息渠道：

```bash
# 每天早上 8:00 推送摘要
0 8 * * * cd /path/to/coros-health && python3 scripts/coros_query.py summary
```

配合 Hermes Agent 的 cron job 可以自动推送到 Telegram、Discord 等。

## Hermes Agent 技能集成

如果你使用 [Hermes Agent](https://hermes-agent.nousresearch.com)，可以直接安装配套技能：

```bash
# 将 skill 目录复制到 Hermes 技能目录
cp -r hermes-skill/ ~/.hermes/skills/coros-health/
```

技能文件在 `hermes-skill/` 目录下，包含完整的 SKILL.md 和参考文档。

安装后在对话中说 "HRV 多少" 或 "昨晚睡得怎么样" 即可触发。

## 技术细节

### Mobile API 加密算法

COROS Mobile API 使用自定义加密链（通过逆向 Android APK 获得）：

```
plaintext → XOR(appKey) → PKCS7-pad → AES-128-CBC → Base64
```

- `appKey`: 16位随机数字字符串，每次登录生成
- AES Key: `appKey` 本身
- AES IV: `weloop3_2015_03#`（硬编码）
- 登录密码先做 MD5 再加密

参考项目: [cygnusb/coros-mcp](https://github.com/cygnusb/coros-mcp)

### API 端点

| 端点 | 方法 | 用途 |
|------|------|------|
| `/account/login` | POST | Web API 登录 |
| `/dashboard/query` | GET | HRV + 体能 (Web) |
| `/coros/user/login` | POST | Mobile API 登录 |
| `/coros/data/statistic/daily` | POST | 睡眠阶段 (Mobile) |

### 数据限制

- HRV 趋势: 最近 **7 天**，无法扩展
- 睡眠概要 (Web API): 仅昨晚时长，无历史
- 睡眠阶段 (Mobile API): 可查历史日期
- 体能评分: 当前快照，无趋势

更长期数据只能通过 COROS App 或网页版 (connect.coros.com) 查看。

## 踩坑记录

详见 [docs/pitfalls.md](docs/pitfalls.md)

## 环境兼容性

| 环境 | 状态 | 备注 |
|------|------|------|
| Linux / macOS | ✅ | 直接运行 |
| Termux (Android) | ✅ | 必须用 pycryptodome |
| Windows | ✅ | 需要 Python 3.8+ |

## License

MIT

## 致谢

- [cygnusb/coros-mcp](https://github.com/cygnusb/coros-mcp) — Mobile API 加密实现参考
- COROS 社区的逆向工程工作
