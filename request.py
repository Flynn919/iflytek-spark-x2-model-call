import os
from openai import OpenAI

# 优先读取 HTTP APIPassword；也可通过 SPARK_API_KEY 和 SPARK_API_SECRET 拼接（ak:sk）
api_key = os.getenv("SPARK_API_PASSWORD") or (
    f"{os.getenv('SPARK_API_KEY', '')}:{os.getenv('SPARK_API_SECRET', '')}".strip(":")
)
if not api_key:
    raise ValueError("请先设置环境变量 SPARK_API_PASSWORD，或同时设置 SPARK_API_KEY 与 SPARK_API_SECRET")

client = OpenAI(
    api_key=api_key,
    base_url="https://spark-api-open.xf-yun.com/v2",
)
# stream_res = True
stream_res = False
stream = client.chat.completions.create(
    messages=[
        {
            "role": "user",
            "content": "你好",
        },
    ],
    model="spark-x",
    stream=stream_res,
    user="123456",
)
full_response = ""
if not stream_res:
    print(stream.to_json())
else:
    for chunk in stream:
        if hasattr(chunk.choices[0].delta, "reasoning_content") and chunk.choices[0].delta.reasoning_content is not None:
            reasoning_content = chunk.choices[0].delta.reasoning_content
            print(reasoning_content, end="", flush=True)  # 实时打印思考模型输出的思考过程每个片段

        if hasattr(chunk.choices[0].delta, "content") and chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            print(content, end="", flush=True)  # 实时打印每个片段
            full_response += content
    print("\n\n ------完整响应：", full_response)