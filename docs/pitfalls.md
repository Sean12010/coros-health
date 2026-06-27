# 踩坑记录 (Pitfalls)

使用 COROS API 过程中遇到的问题及解决方案。

---

## 1. 账号类型混淆

**现象**: Mobile API 返回 `"Account is not registered"`

**原因**: Mobile API 必须用**邮箱** + `accountType=2`，不能用手机号

**解决**:
- Web API → 手机号 + `accountType=1`
- Mobile API → 邮箱 + `accountType=2`

---

## 2. 密码格式

**现象**: `"Please input correct user name and password"`

**原因**: 密码中可能有空格或其他不可见字符

**解决**: 仔细确认密码格式，检查配置文件：
```bash
cat -A ~/.config/coros/config.json
# 确认没有多余的空格、换行符
```

---

## 3. cryptography 安装失败 (Termux)

**现象**: `pip3 install cryptography` 报错 `maturin failed` / `ANDROID_API_LEVEL`

**原因**: `cryptography` 需要 Rust 工具链编译，Termux (Android) 上缺少系统依赖

**解决**: 使用 `pycryptodome`（纯 C 实现，无需 Rust）：
```bash
pip3 install pycryptodome
```

代码中把 `from cryptography...` 改成 `from Crypto.Cipher import AES`。

---

## 4. Token 互相作废

**现象**: 刚登录成功，查询却返回 `"result": "1019"` (token 失效)

**原因**: COROS 每次登录会**立即作废旧 token**。如果用同一账号在多个脚本中分别登录，后登录的会把先登录的踢掉。

**解决**:
- 登录和查询在**同一个脚本**中完成
- 不要同时运行多个脚本
- Token 缓存到文件，避免重复登录

---

## 5. API 端点不存在

**现象**: 请求 `/sleep/query`、`/hrv/query` 等端点返回 404 或空数据

**原因**: COROS Web API 的端点很少，大部分健康数据都在 `/dashboard/query` 一个端点里返回

**不要尝试的端点** (全部不存在):
- `/sleep/query`, `/hrv/query`, `/health/query`
- `/sport/query`, `/sport/list`, `/sport/detail`
- `/user/health`, `/user/sleep`, `/user/hrv`
- `/data/summary`, `/health/summary`

**正确的端点**:
- `POST /account/login` — 登录
- `GET /dashboard/query` — 所有 Web API 数据
- `POST /coros/user/login` — Mobile 登录
- `POST /coros/data/statistic/daily` — Mobile 睡眠数据

---

## 6. happenDay 是整数不是字符串

**现象**: 对 `happenDay` 做字符串切片时报 `TypeError`

**原因**: API 返回的 `happenDay` 是整数 (如 `20260627`)，不是字符串

**解决**: 使用前先 `str()` 转换：
```python
d = str(item.get("happenDay", ""))
date_str = f"{d[:4]}-{d[4:6]}-{d[6:]}"
```

---

## 7. 睡眠数据字段名不直觉

**现象**: 找不到 REM 数据

**原因**: COROS 的 REM 睡眠字段叫 `eyeTime`，不是 `remTime`

**字段映射**:
| API 字段 | 含义 |
|----------|------|
| `deepTime` | 深睡（分钟） |
| `lightTime` | 浅睡（分钟） |
| `eyeTime` | REM 睡眠（分钟） |
| `wakeTime` | 清醒（分钟） |
| `totalSleepTime` | 总睡眠（分钟） |
| `avgHeartRate` | 平均心率 |
| `minHeartRate` | 最低心率 |

---

## 8. getpass 在非交互环境失败

**现象**: 在 `execute_code`、cron job 或 IDE 中运行时，`getpass()` 报错

**原因**: `getpass` 需要终端交互

**解决**: 从配置文件读取密码，不要用 `getpass`：
```python
with open(os.path.expanduser("~/.config/coros/config.json")) as f:
    config = json.load(f)
password = config["password"]
```

---

## 9. Web API 的 sleepData 通常为空

**现象**: `/dashboard/query` 返回的 `sleepData` 里没有详细睡眠数据

**原因**: Web API 的 `sleepData` 只有昨晚的总时长，**没有睡眠阶段详情**

**解决**: 需要睡眠阶段（深睡/浅睡/REM）必须用 Mobile API 的 `/coros/data/statistic/daily`

---

## 10. AES IV 是硬编码的

**现象**: 加密后服务端返回 `"Request exceptions"`

**原因**: AES IV 必须是 `weloop3_2015_03#`（16 字节），这是 COROS 客户端硬编码的值

**正确值**: `b"weloop3_2015_03#"`

这个值是从 COROS Android APK 逆向得到的，参考 [cygnusb/coros-mcp](https://github.com/cygnusb/coros-mcp)。
