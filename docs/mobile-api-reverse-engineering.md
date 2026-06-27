# COROS Mobile API 逆向记录

## 逆向来源

通过分析 COROS Android APK 和参考 [cygnusb/coros-mcp](https://github.com/cygnusb/coros-mcp) 项目获得。

## 登录加密流程

```
1. 生成 16 位随机数字 appKey
2. 密码先做 MD5: pwd_md5 = md5(password)
3. 加密账号: encrypted_account = mobile_encrypt(email, app_key)
4. 加密密码: encrypted_pwd = mobile_encrypt(pwd_md5, app_key)
5. 账号和密码后面都要加 "\n"
```

### mobile_encrypt 函数

```python
def mobile_encrypt(plaintext, app_key):
    key = app_key.encode("ascii")  # 16字节
    data = plaintext.encode("utf-8")

    # XOR
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

    # PKCS7 padding
    pad_len = 16 - (len(xored) % 16)
    padded = xored + bytes([pad_len] * pad_len)

    # AES-128-CBC
    encryptor = AES.new(key, AES.MODE_CBC, b"weloop3_2015_03#")
    ciphertext = encryptor.encrypt(padded)

    return base64.b64encode(ciphertext).decode("ascii")
```

## 登录请求

```python
payload = {
    "account": encrypted_account + "\n",
    "accountType": 2,  # 必须是 2 (邮箱)
    "appKey": app_key,
    "clientType": 1,
    "hasHrCalibrated": 0,
    "kbValidity": 0,
    "pwd": encrypted_pwd + "\n",
    "region": "460|Asia/Shanghai|CN",
    "skipValidation": False,
}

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

POST https://apicn.coros.com/coros/user/login
```

## 睡眠查询

```python
sleep_payload = {
    "allDeviceSleep": 1,
    "dataType": [5],
    "dataVersion": 0,
    "startTime": 20260627,  # YYYYMMDD 整数
    "endTime": 20260627,
    "statisticType": 1,
}

POST https://apicn.coros.com/coros/data/statistic/daily
?accessToken=<token>
Header: accesstoken: <token>
```

## 数据结构

```json
{
  "result": "0000",
  "data": {
    "statisticData": {
      "dayDataList": [{
        "happenDay": 20260627,
        "sleepData": {
          "deepTime": 80,
          "lightTime": 279,
          "eyeTime": 76,
          "wakeTime": 84,
          "totalSleepTime": 435,
          "avgHeartRate": 62,
          "minHeartRate": 41
        }
      }]
    }
  }
}
```

## yfheader 说明

`yfheader` 模拟 iOS 客户端请求头。关键字段：
- `appVersion`: 大整数，版本标识
- `mobileName`: 设备型号，固定 `iPhone15,2,Apple`
- `timezone`: 时区偏移 (8 = UTC+8)
- `versionCode`: 客户端版本号
