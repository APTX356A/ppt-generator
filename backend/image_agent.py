"""
图片Agent - v2.0
Unsplash API真实图片 + picsum占位图降级

工作流:
  get_images_for_content(content)
    ├─ ClipMatcher  → 语义匹配最佳关键词
    ├─ _fetch_image → Unsplash API搜索下载
    │                └─ 失败时降级picsum.photos
    └─ 返回 {"cover": path, "sections": [path1, path2, ...]}
"""

import os
import re
import hashlib
import urllib.request
import urllib.parse
import json

from config import (
    USE_IMAGE_AGENT,
    UNSPLASH_ACCESS_KEY, UNSPLASH_BASE_URL,
    IMAGE_CACHE_DIR, ENABLE_LOGGING,
)


def _log(msg):
    if ENABLE_LOGGING:
        print(f"[ImageAgent] {msg}")


class ImageAgent:
    """
    图片获取Agent

    优先级:
      1. 本地缓存（已下载过的直接复用）
      2. Unsplash API（真实高质量图片）
      3. picsum.photos（占位图，无需Key）
    """

    def __init__(self):
        os.makedirs(IMAGE_CACHE_DIR, exist_ok=True)
        self._has_unsplash = bool(UNSPLASH_ACCESS_KEY)

        # 尝试加载ClipMatcher
        try:
            from clip_matcher import ClipMatcher
            self._matcher = ClipMatcher()
            _log(f"ClipMatcher已加载，模式: {self._matcher.mode}")
        except Exception:
            self._matcher = None
            _log("ClipMatcher未加载，使用内置关键词映射")

    # ══════════════════════════════════════════
    # 公共接口
    # ══════════════════════════════════════════

    def get_images_for_content(self, content: dict) -> dict:
        """
        为整个PPT内容获取图片

        返回:
            {
              "cover":    "/path/to/cover.jpg",
              "sections": ["/path/to/s1.jpg", "/path/to/s2.jpg", ...]
            }
        """
        if not USE_IMAGE_AGENT:
            return {"cover": None, "sections": []}

        _log("开始获取图片...")

        # 封面图
        cover_kw   = self._get_keyword(content.get("title", ""), [])
        cover_path = self._fetch_image(cover_kw, suffix="cover")

        # 各章节图
        section_paths = []
        for i, section in enumerate(content.get("sections", [])):
            kw   = self._get_keyword(
                section.get("title", ""),
                section.get("points", [])
            )
            path = self._fetch_image(kw, suffix=f"s{i+1}")
            section_paths.append(path)

        result = {"cover": cover_path, "sections": section_paths}
        success = sum(1 for p in [cover_path] + section_paths if p)
        _log(f"图片获取完成: {success}/{1+len(section_paths)} 张成功")
        return result

    # ══════════════════════════════════════════
    # 关键词提取
    # ══════════════════════════════════════════

    def _get_keyword(self, title: str, points: list) -> str:
        """优先使用ClipMatcher语义匹配，否则用内置字典"""
        if self._matcher:
            return self._matcher.match(title, points)
        return self._keyword_dict(title)

    def _keyword_dict(self, text: str) -> str:
        """内置关键词字典（ClipMatcher不可用时的后备）"""
        mapping = {
            "人工智能": "artificial intelligence", "AI": "artificial intelligence",
            "机器学习": "machine learning", "深度学习": "deep learning",
            "数据":     "data analytics", "云计算": "cloud computing",
            "网络安全": "cybersecurity", "区块链": "blockchain",
            "Python":   "python programming", "Web": "web development",
            "架构":     "system architecture", "评估": "evaluation metric",
            "总结":     "summary conclusion", "展望": "future technology",
            "背景":     "technology background", "应用": "technology application",
            "多模态":   "multimodal AI", "Agent": "AI agent automation",
            "大模型":   "large language model", "量子": "quantum technology",
            "元宇宙":   "metaverse virtual reality", "碳中和": "green energy",
        }
        for cn, en in mapping.items():
            if cn in text:
                return en
        return "technology professional"

    # ══════════════════════════════════════════
    # 图片下载
    # ══════════════════════════════════════════

    def _fetch_image(self, keyword: str, suffix: str = "") -> str:
        """
        下载图片，返回本地路径
        失败时返回None
        """
        # 生成缓存文件名
        cache_key  = hashlib.md5(keyword.encode()).hexdigest()[:10]
        cache_path = os.path.join(IMAGE_CACHE_DIR, f"{cache_key}_{suffix}.jpg")

        # 命中缓存直接返回
        if os.path.exists(cache_path) and os.path.getsize(cache_path) > 1024:
            _log(f"缓存命中: {keyword[:30]}")
            return cache_path

        # 优先Unsplash
        if self._has_unsplash:
            path = self._download_unsplash(keyword, cache_path)
            if path:
                return path

        # 降级picsum
        return self._download_picsum(keyword, cache_path)

    def _download_unsplash(self, keyword: str, save_path: str) -> str:
        """从Unsplash下载图片"""
        try:
            # 搜索图片
            params = urllib.parse.urlencode({
                "query":       keyword,
                "per_page":    1,
                "orientation": "landscape",
            })
            search_url = f"{UNSPLASH_BASE_URL}/search/photos?{params}"
            req = urllib.request.Request(
                search_url,
                headers={
                    "Authorization": f"Client-ID {UNSPLASH_ACCESS_KEY}",
                    "Accept-Version": "v1",
                }
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode())

            results = data.get("results", [])
            if not results:
                _log(f"Unsplash无结果: {keyword}")
                return None

            # 取第一张图的small尺寸（约400px宽，PPT够用且下载快）
            img_url = results[0]["urls"]["small"]
            urllib.request.urlretrieve(img_url, save_path)
            _log(f"Unsplash下载成功: {keyword[:30]} → {save_path}")
            return save_path

        except Exception as e:
            _log(f"Unsplash下载失败: {keyword[:30]} - {e}")
            return None

    def _download_picsum(self, keyword: str, save_path: str) -> str:
        """从picsum.photos下载占位图（无需Key）"""
        try:
            # 用关键词哈希确保同关键词始终返回同一张图
            seed  = int(hashlib.md5(keyword.encode()).hexdigest(), 16) % 1000
            url   = f"https://picsum.photos/seed/{seed}/800/500"
            urllib.request.urlretrieve(url, save_path)
            _log(f"picsum降级: {keyword[:30]} (seed={seed})")
            return save_path
        except Exception as e:
            _log(f"picsum也失败了: {e}")
            return None

