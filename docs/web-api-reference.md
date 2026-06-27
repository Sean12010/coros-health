# COROS Web API 端点参考

## 可用端点

| 端点 | 方法 | 用途 | 认证 |
|------|------|------|------|
| `/account/login` | POST | 登录获取 token | Body: account + MD5(pwd) |
| `/dashboard/query` | GET | 综合健康数据 | Header: accessToken |

## 登录请求

```json
POST https://teamcnapi.coros.com/account/login

{
  "account": "手机号",
  "accountType": 1,
  "clientType": 1,
  "pwd": "md5(密码)"
}

Response:
{
  "result": "0000",
  "data": {
    "accessToken": "xxx",
    "userId": "xxx",
    "nickname": "xxx",
    "maxHr": 190,
    "rhr": 52
  }
}
```

## Dashboard 查询

```json
GET https://teamcnapi.coros.com/dashboard/query
Header: accessToken: <token>

Response:
{
  "result": "0000",
  "data": {
    "summaryInfo": {
      "sleepHrvData": {
        "avgSleepHrv": 40,
        "sleepHrvBase": 50,
        "sleepHrvList": [
          {"happenDay": 20260621, "avgSleepHrv": 62, "sleepHrvBase": 51}
        ]
      },
      "aerobicEnduranceScore": 70.9,
      "anaerobicCapacityScore": 69.8,
      "anaerobicEnduranceScore": 69.9,
      "fitnessMaxHr": 190,
      "trainingLoad": 45,
      "fullRecoveryHours": 3,
      "sleepData": {
        "lastNightSleepMinutes": 435,
        "sleepQuality": 75
      }
    },
    "sportDataSummary": {
      "count": 128
    }
  }
}
```

## 不可用端点 (不要尝试)

以下端点均不存在或返回空数据：
- `/sleep/query`, `/hrv/query`, `/health/query`
- `/sport/query`, `/sport/list`, `/sport/detail`
- `/user/health`, `/user/sleep`, `/user/hrv`
- `/data/summary`, `/health/summary`

## 错误码

| result | 含义 |
|--------|------|
| `0000` | 成功 |
| `1019` | Token 失效/过期 |
| 其他 | 各种错误，看 message 字段 |

## 数据限制

- HRV 趋势: 固定 7 天
- 睡眠: 仅昨晚总时长，无历史
- 体能: 当前快照
- 运动: 有记录列表但详细数据有限
