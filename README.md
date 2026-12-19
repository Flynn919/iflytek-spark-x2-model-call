# iFlytek Spark X2 模型调用与二维码识别分类系统

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-3776AB.svg?logo=python)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-QRCode-5C3EE8.svg?logo=opencv)](https://opencv.org/)
[![Flask](https://img.shields.io/badge/Flask-API%20Server-000000.svg?logo=flask)](https://flask.palletsprojects.com/)
[![iFlytek Spark](https://img.shields.io/badge/iFlytek-Spark%20X2-0070F3.svg)](https://xinghuo.xfyun.cn/)

本项目面向**全国大学生智能汽车竞赛**场景，提供一套完整的 **二维码识别（OpenCV） + 本地物品模拟服务（Flask） + 科大讯飞星火大模型（Spark X2 / `spark-x`）语义分类推理** 示例代码，用于智能车识别赛道二维码信息并调用大模型完成物品自动归类。

## 系统流程

```text
摄像头 / 二维码图片 / 本地 JSON
        │
        ▼ (OpenCV QRCodeDetector 解析 URL)
Flask 本地模拟服务 (QR code.py)
  ├─ /food        -> 随机返回食品类物品
  ├─ /daily       -> 随机返回日用品类物品
  └─ /electronics -> 随机返回电子产品类物品
        │
        ▼ (OpenAI 兼容接口调用 spark-x)
科大讯飞星火大模型推理分类
  └─ 输出标准类别：食品类 / 日用品类 / 电子产品类 / 其他
```

## 目录与文件说明

| 文件名 | 说明 |
| --- | --- |
| `QR code.py` | 基于 Flask 的物品分类二维码模拟服务端，提供 `/food`、`/daily`、`/electronics`、`/infer/<物品名>` 接口，并可生成对应二维码图片 |
| `Read_QRcode.py` | 核心识别与推理脚本，支持 `camera`（摄像头拍照扫码）和 `json`（本地 JSON 文件）两种输入模式，自动调用星火 `spark-x` 模型输出四分类结果 |
| `request.py` | 科大讯飞星火 OpenAI 兼容接口（`https://spark-api-open.xf-yun.com/v2`）独立最小调用测试脚本，支持非流式输出与流式思维链（`reasoning_content`）实时打印 |
| `sample.json` | JSON 调试模式示例输入（`{"code":200,"result":"苹果"}`） |
| `food_qr.png` / `daily_qr.png` / `electronics_qr.png` | 预生成的三类物品测试二维码图片 |

## 环境依赖

```bash
pip install flask qrcode pillow requests opencv-python numpy openai
```

## 快速开始

### 1. 配置讯飞星火密钥

在运行前，请前往[讯飞开放平台](https://console.xfyun.cn/)申请星火大模型 API 密钥，并填入对应配置（建议改为通过环境变量读取，避免明文硬编码在代码中）：

- `SPARK_APPID`
- `SPARK_API_KEY`
- `SPARK_API_SECRET`

### 2. 启动本地二维码物品模拟服务

```bash
python "QR code.py"
```

启动后可访问本地接口获取随机物品或测试推理，例如：
- `GET /`：查看服务与接口列表
- `GET /food` / `GET /daily` / `GET /electronics`：随机返回对应类别的物品 JSON

### 3. 运行二维码识别与星火推理

在 `Read_QRcode.py` 底部设置运行模式 `MODE`：
- `MODE = "json"`：直接读取 `sample.json` 中的物品并调用星火模型分类（默认）
- `MODE = "camera"`：打开摄像头实时预览，按 **空格键** 拍照并自动解码二维码、请求接口并完成大模型分类，按 **Q** 退出

```bash
python Read_QRcode.py
```

### 4. 单独测试星火 API 连通性

```bash
python request.py
```

可修改 `stream_res = True` 开启流式输出，实时查看推理过程（`reasoning_content`）与最终回复。

## 注意事项

- 若使用摄像头扫码模式，请先启动 `QR code.py`，并确保扫码端与 Flask 服务位于同一局域网（脚本内置了 `127.0.0.1` 自动回退机制）。
- **安全提示**：公开分享或二次开发时，请勿将个人的讯飞 `API_KEY` / `API_SECRET` 明文提交至公开仓库，推荐使用 `.env` 或系统环境变量注入。