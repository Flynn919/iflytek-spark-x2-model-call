import cv2
import numpy as np
import json
from urllib.parse import urlparse
import requests
from openai import OpenAI
import sys
import os




def load_item_from_json(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if data.get("code") != 200:
        raise Exception(f"JSON数据异常: {data}")
    item = data.get("result", "")
    if not item:
        raise Exception("JSON中缺少result字段")
    return item


def scan_qr_code(image_path):
    detector = cv2.QRCodeDetector()
    img = cv2.imdecode(np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise FileNotFoundError(f"无法读取图片: {image_path}")
    data, points, _ = detector.detectAndDecode(img)
    if not data:
        raise ValueError("未检测到二维码，请确认图片中包含有效二维码")
    return data


def fetch_item_from_url(url):
    urls_to_try = [url]
    parsed = urlparse(url)
    if parsed.hostname != "127.0.0.1" and parsed.hostname != "localhost":
        fallback = f"http://127.0.0.1:{parsed.port}{parsed.path}"
        urls_to_try.append(fallback)

    last_error = None
    for u in urls_to_try:
        try:
            resp = requests.get(u, timeout=5)
            resp.raise_for_status()
            result = resp.json()
            if result.get("code") != 200:
                raise Exception(f"API返回错误: {result}")
            return result.get("result", "")
        except requests.ConnectionError as e:
            last_error = e
            continue

    raise ConnectionError(
        f"无法连接到Flask服务,请先启动: python \"QR code.py\"\n"
        f"尝试过的地址: {urls_to_try}\n"
        f"原始错误: {last_error}"
    )


def spark_infer(item_name):
    if not SPARK_API_KEY or not SPARK_API_SECRET:
        raise ValueError("请先设置环境变量 SPARK_API_KEY 和 SPARK_API_SECRET")
    client = OpenAI(
        api_key=f"{SPARK_API_KEY}:{SPARK_API_SECRET}",
        base_url="https://spark-api-open.xf-yun.com/v2",
    )

    prompt = f"""请对物品【{item_name}】进行分类，只能输出以下四个选项中的一个：
食品类、日用品类、电子产品类、其他
不要任何解释、标点符号或多余文字，只返回分类名称。"""

    response = client.chat.completions.create(
        messages=[
            {"role": "user", "content": prompt}
        ],
        model="spark-x",
        stream=False,
        user="123456",
    )

    category = response.choices[0].message.content.strip()

    allowed = ["食品类", "日用品类", "电子产品类", "其他"]
    if category not in allowed:
        category = "其他"
    return category


def run_json_mode(json_path):
    print(f"[1/2] 读取JSON文件: {json_path}")
    item_name = load_item_from_json(json_path)
    print(f"  -> 物品名称: {item_name}")

    print(f"[2/2] 星火大模型推理分类...")
    category = spark_infer(item_name)
    print(f"  -> 推理结果: {category}")

    print("\n" + "=" * 40)
    print(f"  物品: {item_name}")
    print(f"  分类: {category}")
    print("=" * 40)

    return {
        "code": 200,
        "物品": item_name,
        "星火分类结果": category
    }


def run_qr_mode(image_path):
    print(f"[1/3] 扫描二维码: {image_path}")
    url = scan_qr_code(image_path)
    print(f"  -> 解析地址: {url}")

    print(f"[2/3] 请求该URL获取物品信息...")
    item_name = fetch_item_from_url(url)
    print(f"  -> 物品名称: {item_name}")

    print(f"[3/3] 星火大模型推理分类...")
    category = spark_infer(item_name)
    print(f"  -> 推理结果: {category}")

    print("\n" + "=" * 40)
    print(f"  物品: {item_name}")
    print(f"  分类: {category}")
    print("=" * 40)

    return {
        "code": 200,
        "物品": item_name,
        "星火分类结果": category
    }


def scan_qr_from_camera():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("无法打开摄像头，请检查设备")

    detector = cv2.QRCodeDetector()
    print("摄像头已启动，请将二维码对准镜头...")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        data, points, _ = detector.detectAndDecode(frame)

        if points is not None:
            pts = points.astype(np.int32)
            for i in range(pts.shape[1]):
                pt1 = tuple(pts[0, i])
                pt2 = tuple(pts[0, (i + 1) % pts.shape[1]])
                cv2.line(frame, pt1, pt2, (0, 255, 0), 2)

        if data:
            cv2.putText(frame, "QR Detected! Press Space to confirm",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        else:
            cv2.putText(frame, "Aiming... Press Q to quit",
                        (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

        cv2.imshow("QR Scanner - Press Space to capture, Q to quit", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            return None
        if key == ord(' ') and data:
            cap.release()
            cv2.destroyAllWindows()
            return data

    cap.release()
    cv2.destroyAllWindows()
    return None


def run_camera_mode():
    print("[1/3] 摄像头实时扫描二维码...")
    url = scan_qr_from_camera()

    if url is None:
        print("已取消扫描")
        return None

    print(f"  -> 解析地址: {url}")

    print(f"[2/3] 请求该URL获取物品信息...")
    item_name = fetch_item_from_url(url)
    print(f"  -> 物品名称: {item_name}")

    print(f"[3/3] 星火大模型推理分类...")
    category = spark_infer(item_name)
    print(f"  -> 推理结果: {category}")

    print("\n" + "=" * 40)
    print(f"  物品: {item_name}")
    print(f"  分类: {category}")
    print("=" * 40)

    return {
        "code": 200,
        "物品": item_name,
        "星火分类结果": category
    }


def run_camera_save_mode():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        raise RuntimeError("无法打开摄像头，请检查设备")

    print("摄像头已启动，请将二维码对准镜头...")
    print("按 空格键 拍照保存，按 Q 退出")

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        cv2.putText(frame, "Press Space to capture, Q to quit",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.imshow("Camera - Capture QR", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            cap.release()
            cv2.destroyAllWindows()
            print("已取消拍照")
            return None
        if key == ord(' '):
            cv2.imwrite(CAPTURE_SAVE_PATH, frame)
            print(f"照片已保存: {CAPTURE_SAVE_PATH}")
            break

    cap.release()
    cv2.destroyAllWindows()

    print("[1/3] 扫描保存的照片...")
    url = scan_qr_code(CAPTURE_SAVE_PATH)
    print(f"  -> 解析地址: {url}")

    print(f"[2/3] 请求该URL获取物品信息...")
    item_name = fetch_item_from_url(url)
    print(f"  -> 物品名称: {item_name}")

    print(f"[3/3] 星火大模型推理分类...")
    category = spark_infer(item_name)
    print(f"  -> 推理结果: {category}")

    print("\n" + "=" * 40)
    print(f"  物品: {item_name}")
    print(f"  分类: {category}")
    print("=" * 40)

    return {
        "code": 200,
        "物品": item_name,
        "星火分类结果": category
    }
SPARK_API_SECRET = os.getenv("SPARK_API_SECRET", "")
SPARK_API_KEY = os.getenv("SPARK_API_KEY", "")
MODE = "json"
CAPTURE_SAVE_PATH = "captured_qr.png"
JSON_PATH = "./sample.json"
if __name__ == '__main__':
    try:
        if MODE == "camera":
            result = run_camera_save_mode()
        elif MODE == "json":
            result = run_json_mode(JSON_PATH)
        else:
            print(f"未知模式: {MODE}")
            print("支持的模式: camera / json")
            sys.exit(1)

        if result:
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"\n[错误] {e}")
        sys.exit(1)
