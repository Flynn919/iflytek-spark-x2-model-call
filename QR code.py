import os
from flask import Flask, Response
import json
import random
import qrcode
import socket
import time
import hmac
import hashlib
import base64
from urllib.parse import quote
import requests

SPARK_APPID = os.getenv("SPARK_APPID", "")
SPARK_API_SECRET = os.getenv("SPARK_API_SECRET", "")
SPARK_API_KEY = os.getenv("SPARK_API_KEY", "")

app = Flask(__name__)

@app.route('/')
def index():
    return Response(
        json.dumps({
            "code": 200,
            "服务": "物品分类二维码API",
            "接口": {
                "/food": "随机返回一个食品类物品",
                "/daily": "随机返回一个日用品类物品",
                "/electronics": "随机返回一个电子产品类物品",
                "/infer/<物品名>": "使用星火大模型对物品进行分类"
            }
        }, ensure_ascii=False),
        mimetype='application/json; charset=utf-8'
    )

subclasses = {
    "食品类": ["苹果", "香蕉", "猪肉", "面包", "牛奶"],
    "日用品类": ["毛巾", "牙刷", "T恤衫", "棉被", "纸巾"],
    "电子产品类": ["手机", "耳机", "充电宝", "鼠标", "键盘"]
    }

# 食品类二维码接口：/food
@app.route('/food')
def get_food():
    result = random.choice(subclasses["食品类"])
    data = {
        "code": 200,
        "result": result
    }
    return Response(json.dumps(data, ensure_ascii=False), mimetype='application/json; charset=utf-8')

# 日用品类二维码接口：/daily
@app.route('/daily')
def get_daily():
    result = random.choice(subclasses["日用品类"])
    data = {
        "code": 200,
        "result": result
    }
    return Response(json.dumps(data, ensure_ascii=False), mimetype='application/json; charset=utf-8')

# 电子类二维码接口：/electronics
@app.route('/electronics')
def get_electronics():
    result = random.choice(subclasses["电子产品类"])
    data = {
        "code": 200,
        "result": result
    }
    return Response(json.dumps(data, ensure_ascii=False), mimetype='application/json; charset=utf-8')

def get_spark_url():
    """按官方文档生成鉴权URL"""
    if not SPARK_API_KEY or not SPARK_API_SECRET:
        raise ValueError("请先设置环境变量 SPARK_APPID、SPARK_API_KEY 和 SPARK_API_SECRET")
    host = "spark-api.xf-yun.com"
    path = "/v1.1/chat"
    date = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime())

    # 1. 生成签名
    signature_origin = f"host: {host}\ndate: {date}\nPOST {path} HTTP/1.1"
    signature_sha = hmac.new(SPARK_API_SECRET.encode('utf-8'),
                             signature_origin.encode('utf-8'),
                             digestmod=hashlib.sha256).digest()
    signature = base64.b64encode(signature_sha).decode('utf-8')

    # 2. 生成authorization
    authorization_origin = (
        f'api_key="{SPARK_API_KEY}", '
        'algorithm="hmac-sha256", '
        'headers="host date request-line", '
        f'signature="{signature}"'
    )
    authorization = base64.b64encode(authorization_origin.encode('utf-8')).decode('utf-8')

    # 3. URL编码参数
    url = (
        f"https://{host}{path}"
        f"?authorization={quote(authorization)}"
        f"&date={quote(date)}"
        f"&host={quote(host)}"
    )
    return url

@app.route('/infer/<string:item>')
def infer_item(item):
    try:
        url = get_spark_url()
        prompt = f"""请对物品【{item}】进行分类，只能输出以下四个选项中的一个：
食品类、日用品类、电子产品类、其他
不要任何解释、标点符号或多余文字，只返回分类名称。"""

        # 请求体格式
        data = {
            "header": {
                "app_id": SPARK_APPID,
                "uid": "user123"
            },
            "parameter": {
                "chat": {
                    "domain": "generalv3",
                    "temperature": 0.1,
                    "max_tokens": 10
                }
            },
            "payload": {
                "message": {
                    "text": [
                        {"role": "user", "content": prompt}
                    ]
                }
            }
        }

        print("请求体:", json.dumps(data, ensure_ascii=False))
        resp = requests.post(url, json=data, timeout=15)
        print("状态码:", resp.status_code)
        print("原始响应:", resp.text)

        if resp.status_code != 200:
            raise Exception(f"HTTP错误: {resp.status_code}, {resp.text}")

        result = resp.json()

        # 解析响应
        if result["header"]["code"] != 0:
            raise Exception(f"API错误: {result['header']['message']}")

        choices = result["payload"]["choices"]
        if choices["status"] == 2:  # 结束标志
            category = choices["text"][0]["content"].strip()
        else:
            category = choices["text"][0]["content"].strip()

        # 兜底校验
        allowed = ["食品类", "日用品类", "电子产品类", "其他"]
        if category not in allowed:
            category = "其他"

        return Response(
            json.dumps({
                "code": 200,
                "物品": item,
                "星火分类结果": category
            }, ensure_ascii=False),
            mimetype="application/json; charset=utf-8"
        )

    except Exception as e:
        print(f"错误: {e}")
        return Response(
            json.dumps({"code": 500, "错误": str(e)}, ensure_ascii=False),
            mimetype="application/json; charset=utf-8"
        )
# 获取本机IP
def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

# 生成二维码
def generate_qr_codes():
    local_ip = get_local_ip()
    base_url = f"http://{local_ip}:5000"
    urls = {
        "食品类": f"{base_url}/food",
        "日用品类": f"{base_url}/daily",
        "电子产品类": f"{base_url}/electronics"
    }


    file_names = {
        "食品类": "food_qr.png",
        "日用品类": "daily_qr.png",
        "电子产品类": "electronics_qr.png"
    }

    for name, url in urls.items():
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color='black', back_color='white')
        filename = file_names[name]
        img.save(filename)
        print(f"[OK] {name} 二维码已生成：{filename}")
        print(f"[URL] 访问地址：{url}")

    return urls

if __name__ == '__main__':
    generate_qr_codes()
    app.run(host='0.0.0.0', port=5000, debug=True)
