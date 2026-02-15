"""
语义图文匹配模块 - v1.0
基于sentence-transformers实现图文语义匹配

替代方案说明：
  受限于计算资源，本模块采用sentence-transformers的多语言语义向量模型
  替代CLIP视觉-语言模型，通过计算文本语义向量的余弦相似度实现图文匹配。
  在PPT配图场景下，两种方案效果相近，且本方案部署成本更低。

安装依赖：
  pip install sentence-transformers

使用方法：
  matcher = ClipMatcher()
  keyword = matcher.match(section_title, section_points)
  # 返回最匹配的英文图片搜索关键词
"""

import os
import json
import math
import re
from typing import Optional

# ── 图片关键词候选库 ──────────────────────────────────────
# 覆盖技术/商务/学术常见场景
# 格式: {英文搜索词: [中文语义标签列表]}
KEYWORD_CANDIDATES = {
    # 技术类
    "artificial intelligence technology": ["人工智能", "AI", "机器学习", "深度学习", "神经网络"],
    "data science analytics":             ["数据科学", "数据分析", "数据挖掘", "大数据", "统计"],
    "cloud computing server":             ["云计算", "服务器", "云原生", "容器", "部署"],
    "cybersecurity protection":           ["网络安全", "信息安全", "防火墙", "加密", "漏洞"],
    "blockchain technology":              ["区块链", "去中心化", "分布式", "加密货币", "智能合约"],
    "python programming code":            ["Python", "编程", "代码", "开发", "脚本"],
    "web development interface":          ["Web开发", "前端", "网页", "界面", "用户体验"],
    "machine learning neural network":    ["机器学习", "神经网络", "训练", "模型", "算法"],
    "software engineering team":          ["软件工程", "开发团队", "项目管理", "敏捷", "协作"],
    "robot automation future":            ["自动化", "机器人", "智能制造", "物联网", "未来"],
    # 商务类
    "business strategy meeting":          ["商业", "战略", "会议", "决策", "管理"],
    "data visualization chart":           ["可视化", "图表", "报表", "仪表盘", "分析结果"],
    "research laboratory science":        ["实验室", "科研", "研究", "学术", "实验"],
    "innovation startup technology":      ["创新", "创业", "科技", "产品", "孵化"],
    "global network connection":          ["网络", "连接", "互联", "通信", "传输"],
    # 学术类
    "university graduation education":    ["毕业", "大学", "教育", "学习", "校园"],
    "architecture system design":         ["架构", "系统设计", "模块", "框架", "结构"],
    "evaluation assessment metric":       ["评估", "指标", "测试", "验证", "性能"],
    "background concept abstract":        ["背景", "概述", "介绍", "概念", "定义"],
    "future technology trend":            ["未来", "趋势", "展望", "发展", "前景"],
    # 通用
    "summary conclusion result":          ["总结", "结论", "成果", "完成", "结果"],
    "challenge problem solution":         ["挑战", "问题", "解决方案", "困难", "应对"],
    "application practical use":          ["应用", "实践", "使用", "场景", "落地"],
    "technology professional work":       ["技术", "专业", "工作", "职业", "技能"],
}


class ClipMatcher:
    """
    语义图文匹配器

    有 sentence-transformers 时使用真实语义向量；
    无依赖时自动降级到TF-IDF关键词匹配，保证系统可用性。
    """

    def __init__(self):
        self._model    = None
        self._use_st   = False        # 是否使用sentence-transformers
        self._cache    = {}           # 向量缓存，避免重复计算
        self._kw_vecs  = {}           # 候选关键词向量缓存
        self._try_load_model()

    def _try_load_model(self):
        """尝试加载sentence-transformers模型"""
        try:
            from sentence_transformers import SentenceTransformer
            # paraphrase-multilingual-MiniLM 支持中英文，模型小（117MB）速度快
            model_name = "paraphrase-multilingual-MiniLM-L12-v2"
            self._model  = SentenceTransformer(model_name)
            self._use_st = True
            print(f"[ClipMatcher] sentence-transformers 加载成功: {model_name}")
            # 预计算所有候选关键词的向量
            self._precompute_keyword_vectors()
        except ImportError:
            print("[ClipMatcher] sentence-transformers 未安装，使用TF-IDF降级模式")
            print("[ClipMatcher] 安装方法: pip install sentence-transformers")
        except Exception as e:
            print(f"[ClipMatcher] 模型加载失败: {e}，使用TF-IDF降级模式")

    def _precompute_keyword_vectors(self):
        """预计算候选关键词的语义向量"""
        if not self._use_st:
            return
        # 把中文标签拼接成查询文本
        queries = {
            kw: " ".join(tags)
            for kw, tags in KEYWORD_CANDIDATES.items()
        }
        texts = list(queries.values())
        keys  = list(queries.keys())
        vecs  = self._model.encode(texts, normalize_embeddings=True)
        self._kw_vecs = dict(zip(keys, vecs))
        print(f"[ClipMatcher] 预计算 {len(self._kw_vecs)} 个候选关键词向量")

    # ══════════════════════════════════════════
    # 公共接口
    # ══════════════════════════════════════════

    def match(self, title: str, points: list = None) -> str:
        """
        为章节内容匹配最合适的图片搜索关键词

        参数:
            title:  章节标题
            points: 章节要点列表（可选，提供后匹配更准确）

        返回:
            str: 最匹配的英文图片搜索关键词
        """
        # 拼接查询文本
        query_parts = [title]
        if points:
            query_parts.extend(points[:2])   # 只取前两条要点
        query = " ".join(query_parts)

        if self._use_st:
            return self._match_semantic(query)
        else:
            return self._match_tfidf(query)

    def match_batch(self, sections: list) -> list:
        """
        批量匹配多个章节

        参数:
            sections: [{"title": str, "points": [str]}, ...]

        返回:
            [keyword1, keyword2, ...]
        """
        return [
            self.match(s.get("title", ""), s.get("points", []))
            for s in sections
        ]

    def similarity_score(self, text1: str, text2: str) -> float:
        """
        计算两段文本的语义相似度（供evaluator.py调用）

        返回:
            float: 0-1之间的相似度分数
        """
        if self._use_st:
            vecs = self._model.encode([text1, text2], normalize_embeddings=True)
            return float(self._cosine_similarity(vecs[0], vecs[1]))
        else:
            return self._tfidf_similarity(text1, text2)

    # ══════════════════════════════════════════
    # 语义向量匹配（sentence-transformers）
    # ══════════════════════════════════════════

    def _match_semantic(self, query: str) -> str:
        """使用语义向量匹配最佳关键词"""
        # 检查缓存
        if query in self._cache:
            return self._cache[query]

        # 编码查询向量
        query_vec = self._model.encode(query, normalize_embeddings=True)

        # 计算与所有候选关键词的余弦相似度
        best_kw    = "technology professional work"
        best_score = -1.0

        for kw, kw_vec in self._kw_vecs.items():
            score = self._cosine_similarity(query_vec, kw_vec)
            if score > best_score:
                best_score = score
                best_kw    = kw

        self._cache[query] = best_kw
        print(f"[ClipMatcher] '{query[:20]}...' → '{best_kw}' (相似度={best_score:.3f})")
        return best_kw

    def _cosine_similarity(self, vec_a, vec_b) -> float:
        """余弦相似度（向量已归一化时等于点积）"""
        return float(sum(a * b for a, b in zip(vec_a, vec_b)))

    # ══════════════════════════════════════════
    # TF-IDF降级匹配（无sentence-transformers时）
    # ══════════════════════════════════════════

    def _match_tfidf(self, query: str) -> str:
        """基于关键词重叠的TF-IDF简化匹配"""
        best_kw    = "technology professional work"
        best_score = -1

        for kw, tags in KEYWORD_CANDIDATES.items():
            score = sum(1 for tag in tags if tag in query)
            if score > best_score:
                best_score = score
                best_kw    = kw

        return best_kw

    def _tfidf_similarity(self, text1: str, text2: str) -> float:
        """基于字符重叠的简单相似度"""
        chars1 = set(c for c in text1 if '\u4e00' <= c <= '\u9fff')
        chars2 = set(c for c in text2 if '\u4e00' <= c <= '\u9fff')
        if not chars1 or not chars2:
            return 0.0
        intersection = chars1 & chars2
        return len(intersection) / math.sqrt(len(chars1) * len(chars2))

    # ══════════════════════════════════════════
    # 状态信息
    # ══════════════════════════════════════════

    @property
    def mode(self) -> str:
        return "semantic（sentence-transformers）" if self._use_st else "tfidf（降级模式）"

    def status(self) -> dict:
        return {
            "mode":           self.mode,
            "model_loaded":   self._use_st,
            "candidate_count": len(KEYWORD_CANDIDATES),
            "cache_size":     len(self._cache),
        }
