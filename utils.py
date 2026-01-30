import os
import requests
from dotenv import load_dotenv
from langchain_community.chat_models import ChatTongyi
from duckduckgo_search import DDGS
from dashscope import ImageSynthesis

load_dotenv()

def get_llm():
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key or api_key == "YOUR_API_KEY_HERE":
        print("Warning: DASHSCOPE_API_KEY is not set or is the placeholder. Please set it in .env file.")
    
    return ChatTongyi(
        model_name="qwen-max",
        dashscope_api_key=api_key
    )

def search_image(query: str, max_results: int = 1) -> str:
    """使用 DuckDuckGo 搜索图片并返回第一张图片的 URL"""
    print(f"    [Search] 正在搜索图片: {query}...")
    try:
        with DDGS() as ddgs:
            results = list(ddgs.images(query, max_results=max_results))
            if results:
                return results[0]['image']
    except Exception as e:
        print(f"    [Search] 搜索图片出错: {e}")
    return ""

def generate_image(prompt: str, output_dir: str = "images") -> str:
    """使用通义万相生成图片并保存到本地"""
    print(f"    [Wanx] 正在生成图片: {prompt}...")
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        
    try:
        rsp = ImageSynthesis.call(model=ImageSynthesis.Models.wanx_v1,
                                 prompt=prompt,
                                 n=1,
                                 size='1024*1024',
                                 api_key=api_key)
        if rsp.status_code == 200:
            img_url = rsp.output.results[0].url
            img_data = requests.get(img_url).content
            filename = f"img_{hash(prompt)}.png"
            filepath = os.path.join(output_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(img_data)
            return filepath
        else:
            print(f"    [Wanx] 生成图片失败: {rsp.message}")
    except Exception as e:
        print(f"    [Wanx] 生成图片出错: {e}")
    return ""

def download_image(url: str, output_dir: str = "images") -> str:
    """下载图片到本地"""
    if not url:
        return ""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    try:
        img_data = requests.get(url, timeout=10).content
        filename = f"search_{hash(url)}.jpg"
        filepath = os.path.join(output_dir, filename)
        with open(filepath, 'wb') as f:
            f.write(img_data)
        return filepath
    except Exception as e:
        print(f"    [Download] 下载图片失败: {e}")
    return ""
