"""
FastAPI服务器 - 升级版 v2.1
新增: ImageAgent 集成，生成PPT时自动为每页匹配配图
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import os
import uuid
from datetime import datetime

from data.content_database import get_content, get_available_topics
from content_generator import ContentGenerator
from ppt_builder import PPTBuilder
from config import API_PROVIDER, get_active_provider, USE_IMAGE_AGENT

app = FastAPI(title="PPT Generator API", version="2.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class GenerateRequest(BaseModel):
    topic: str
    requirements: Optional[str] = None

class GenerateResponse(BaseModel):
    success: bool
    message: str
    filename: Optional[str] = None
    download_url: Optional[str] = None

@app.get("/")
async def root():
    return {"name": "PPT Generator API", "version": "2.1.0", "provider": API_PROVIDER}

@app.get("/api/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/api/topics")
async def get_topics():
    topics = get_available_topics()
    return {"topics": topics, "count": len(topics)}

@app.get("/api/status")
async def get_status():
    info = get_active_provider()
    use_img = USE_IMAGE_AGENT
    return {
        "provider": API_PROVIDER,
        "model": info.get("model", ""),
        "configured": info.get("configured", False),
        "image_agent": use_img,
        "gpt4_enabled": API_PROVIDER == "openai",
        "gpt4_configured": info.get("configured", False) if API_PROVIDER == "openai" else False,
        "available_topics": get_available_topics(),
    }

@app.post("/api/generate", response_model=GenerateResponse)
async def generate_ppt(request: GenerateRequest):
    try:
        print(f"\n{'='*50}\n[请求] 主题: {request.topic}")

        # 1. 生成文字内容
        generator = ContentGenerator()
        try:
            content = generator.generate(topic=request.topic, user_requirements=request.requirements)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

        # 2. 获取配图（USE_IMAGE_AGENT=true 时启用）
        images = None
        if USE_IMAGE_AGENT:
            try:
                from image_agent import ImageAgent
                images = ImageAgent().get_images_for_content(content)
            except Exception as e:
                print(f"[图片] 获取失败，跳过: {e}")

        # 3. 构建PPT
        uid = uuid.uuid4().hex[:8]
        filename = f"{request.topic.lower().replace(' ', '_')[:20]}_{uid}.pptx"
        output_path = PPTBuilder().build(content, filename, images=images)
        print(f"[完成] {output_path}")

        return GenerateResponse(success=True, message="PPT生成成功",
                                filename=filename, download_url=f"/api/download/{filename}")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")

@app.get("/api/download/{filename}")
async def download_ppt(filename: str):
    path = os.path.join("output", filename)
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(path=path, filename=filename,
                        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation")

@app.on_event("startup")
async def startup():
    info = get_active_provider()
    use_img = USE_IMAGE_AGENT
    print(f"\n{'='*50}\n  PPT Generator API v2.1\n  提供商: {info['name']}\n  图片Agent: {'已启用' if use_img else '未启用'}\n{'='*50}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
