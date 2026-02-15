"""
多Agent工作流模块 - v1.0
基于任务分解的多Agent协同架构

Agent分工：
  PlannerAgent  → 需求理解 + PPT大纲规划
  ContentAgent  → 每章节详细内容生成
  VisualAgent   → 视觉元素关键词提取与匹配
  ReviewAgent   → 质量评估 + 自反思优化

工作流：
  AgentWorkflow.run(topic, requirements)
      └─ PlannerAgent.plan()
      └─ ContentAgent.generate()
      └─ VisualAgent.enrich()
      └─ ReviewAgent.review()   ← 不合格则触发重试
      └─ 返回最终标准化内容
"""

import json
import re
import time
from typing import Optional
from config import (
    API_PROVIDER,
    OPENAI_API_KEY, OPENAI_MODEL, OPENAI_TEMPERATURE,
    ANTHROPIC_API_KEY, CLAUDE_MODEL, CLAUDE_TEMPERATURE,
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_TEMPERATURE,
    ENABLE_LOGGING,
)

# ── 日志 ──────────────────────────────────────────────────
def _log(agent: str, msg: str):
    if ENABLE_LOGGING:
        print(f"[{agent}] {msg}")


# ══════════════════════════════════════════════════════════
# LLM调用基类（所有Agent共用）
# ══════════════════════════════════════════════════════════

class BaseLLMAgent:
    """
    提供统一的LLM调用接口
    子类只需调用 self._chat(prompt, system) 即可
    """

    def __init__(self):
        self._openai  = None
        self._claude  = None
        self._init_clients()

    def _init_clients(self):
        if API_PROVIDER == "openai" and OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai = OpenAI(api_key=OPENAI_API_KEY)
            except Exception:
                pass
        elif API_PROVIDER == "claude" and ANTHROPIC_API_KEY:
            try:
                import anthropic
                self._claude = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
            except Exception:
                pass
        elif API_PROVIDER == "deepseek" and DEEPSEEK_API_KEY:
            try:
                from openai import OpenAI   # DeepSeek兼容OpenAI SDK
                self._openai = OpenAI(
                    api_key=DEEPSEEK_API_KEY,
                    base_url=DEEPSEEK_BASE_URL,
                )
            except Exception:
                pass

    def _chat(self, prompt: str, system: str = "") -> str:
        """
        向LLM发送请求，返回文本响应
        如果没有API则返回空字符串
        """
        if self._openai:
            return self._chat_openai(prompt, system)
        elif self._claude:
            return self._chat_claude(prompt, system)
        else:
            return ""   # 无API时返回空，由子类处理降级

    def _chat_openai(self, prompt: str, system: str) -> str:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.append({"role": "user", "content": prompt})
        model = DEEPSEEK_MODEL if API_PROVIDER == "deepseek" else OPENAI_MODEL
        temp  = DEEPSEEK_TEMPERATURE if API_PROVIDER == "deepseek" else OPENAI_TEMPERATURE
        resp = self._openai.chat.completions.create(
            model=model,
            messages=msgs,
            temperature=temp,
            max_tokens=2000,
        )
        return resp.choices[0].message.content

    def _chat_claude(self, prompt: str, system: str) -> str:
        resp = self._claude.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=2000,
            system=system or "你是一个专业助手。",
            messages=[{"role": "user", "content": prompt}],
            temperature=CLAUDE_TEMPERATURE,
        )
        return resp.content[0].text

    def _parse_json(self, text: str) -> Optional[dict]:
        """从LLM响应中提取JSON，容错解析"""
        cleaned = re.sub(r'```(?:json)?\s*', '', text).strip()
        match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if match:
            cleaned = match.group(0)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return None

    @property
    def has_api(self) -> bool:
        return self._openai is not None or self._claude is not None


# ══════════════════════════════════════════════════════════
# Agent 1：PlannerAgent — 需求理解 + 大纲规划
# ══════════════════════════════════════════════════════════

class PlannerAgent(BaseLLMAgent):
    """
    职责：理解用户意图，规划PPT整体结构（大纲）
    输入：topic（主题）, requirements（补充要求）
    输出：{title, subtitle, outline: [{title, key_points}...], style_hint}
    """

    NAME = "PlannerAgent"

    def plan(self, topic: str, requirements: str = None) -> dict:
        _log(self.NAME, f"开始规划: {topic}")
        t0 = time.time()

        if self.has_api:
            result = self._plan_with_llm(topic, requirements)
        else:
            result = self._plan_fallback(topic)

        _log(self.NAME, f"规划完成，耗时 {time.time()-t0:.1f}s，"
                        f"章节数: {len(result.get('outline', []))}")
        return result

    def _plan_with_llm(self, topic: str, requirements: str = None) -> dict:
        system = (
            "你是一位资深演讲教练和PPT设计专家。"
            "你擅长将复杂主题分解为清晰、有逻辑的演示结构。"
            "只返回合法JSON，不含其他文字。"
        )
        prompt = f"""分析主题"{topic}"，为其规划一个专业PPT的整体结构。

{f'用户补充要求：{requirements}' if requirements else ''}

请返回如下JSON（不含其他文字）：
{{
  "title": "PPT主标题（简洁有力）",
  "subtitle": "副标题（一句话点明核心价值）",
  "slide_count": 6,
  "style_hint": "建议的视觉风格（如：科技感/学术严谨/商务简洁）",
  "outline": [
    {{
      "section_index": 1,
      "title": "章节标题",
      "purpose": "本章节要达到的目的（一句话）",
      "key_points": ["核心要点1", "核心要点2", "核心要点3"]
    }}
  ],
  "conclusion_theme": "总结页的核心思想（一句话）"
}}

outline 必须包含3个章节，key_points 每项 3-5 个。"""

        raw = self._chat(prompt, system)
        data = self._parse_json(raw)
        if data and "outline" in data:
            return data
        _log(self.NAME, "LLM响应解析失败，使用降级方案")
        return self._plan_fallback(topic)

    def _plan_fallback(self, topic: str) -> dict:
        """无API时的降级大纲"""
        return {
            "title":    topic,
            "subtitle": f"{topic}的系统介绍与分析",
            "slide_count": 6,
            "style_hint": "专业商务",
            "outline": [
                {
                    "section_index": 1,
                    "title": "背景与概述",
                    "purpose": "建立主题认知，引出核心问题",
                    "key_points": ["背景介绍", "现状分析", "研究意义"]
                },
                {
                    "section_index": 2,
                    "title": "核心内容",
                    "purpose": "深入讲解主题核心技术与方法",
                    "key_points": ["关键技术", "实现方法", "典型案例"]
                },
                {
                    "section_index": 3,
                    "title": "总结与展望",
                    "purpose": "提炼价值，展望未来发展方向",
                    "key_points": ["主要成果", "存在问题", "未来方向"]
                },
            ],
            "conclusion_theme": f"{topic}具有重要价值，值得持续深入研究。"
        }


# ══════════════════════════════════════════════════════════
# Agent 2：ContentAgent — 详细内容生成
# ══════════════════════════════════════════════════════════

class ContentAgent(BaseLLMAgent):
    """
    职责：根据PlannerAgent的大纲，为每个章节生成详细文字内容
    输入：plan（PlannerAgent输出）
    输出：标准化content字典（可直接传给PPTBuilder）
    """

    NAME = "ContentAgent"

    def generate(self, plan: dict) -> dict:
        _log(self.NAME, f"开始生成内容，共 {len(plan['outline'])} 个章节")
        t0 = time.time()

        sections = []
        for item in plan["outline"]:
            section = self._generate_section(item, plan["title"])
            sections.append(section)
            _log(self.NAME, f"  ✓ 章节 {item['section_index']}: {item['title']}")

        content = {
            "title":      plan["title"],
            "subtitle":   plan["subtitle"],
            "sections":   sections,
            "conclusion": self._generate_conclusion(plan),
            # 附加元数据（供ReviewAgent和PPTBuilder使用）
            "_meta": {
                "style_hint":   plan.get("style_hint", "专业商务"),
                "slide_count":  plan.get("slide_count", 6),
                "agent":        "multi-agent-workflow",
                "gen_time":     round(time.time() - t0, 2),
            }
        }

        _log(self.NAME, f"内容生成完成，耗时 {time.time()-t0:.1f}s")
        return content

    def _generate_section(self, outline_item: dict, topic: str) -> dict:
        if not self.has_api:
            return self._section_fallback(outline_item)

        system = (
            "你是一位内容撰写专家，擅长为PPT生成精炼、专业的要点内容。"
            "每个要点应是完整的句子，长度15-30字。只返回JSON。"
        )
        prompt = f"""为PPT章节生成详细内容。

主题：{topic}
章节标题：{outline_item['title']}
章节目的：{outline_item.get('purpose', '')}
参考要点：{outline_item.get('key_points', [])}

返回JSON（不含其他文字）：
{{
  "title": "{outline_item['title']}",
  "points": [
    "要点1：具体内容（15-30字）",
    "要点2：具体内容（15-30字）",
    "要点3：具体内容（15-30字）",
    "要点4：具体内容（15-30字）"
  ]
}}

要求：4个要点，每条独立成句，专业准确，避免空话。"""

        raw  = self._chat(prompt, system)
        data = self._parse_json(raw)
        if data and "points" in data:
            return data
        return self._section_fallback(outline_item)

    def _generate_conclusion(self, plan: dict) -> str:
        if not self.has_api:
            return plan.get("conclusion_theme", f"{plan['title']}值得深入研究与实践。")

        system = "你是一位演讲专家，擅长提炼演讲结语。只返回一句话，不超过60字。"
        title = plan['title']
        theme = plan.get('conclusion_theme', '')
        prompt = (
            f"为主题《{title}》的PPT写一句有力的总结语。"
            f"核心思想：{theme}\n"
            "要求：简洁有力，富有感召力，不超过60字，直接返回文字，不加引号。"
        )
        raw = self._chat(prompt, system).strip().strip('"').strip('"').strip('"')
        return raw if raw else plan.get("conclusion_theme", "")

    def _section_fallback(self, item: dict) -> dict:
        points = item.get("key_points", [])
        if not points:
            points = ["核心概念介绍", "主要方法分析", "应用场景探讨", "发展趋势展望"]
        # 补足到4条
        while len(points) < 4:
            points.append(f"{item['title']}的深入分析")
        return {"title": item["title"], "points": points[:4]}


# ══════════════════════════════════════════════════════════
# Agent 3：VisualAgent — 视觉元素规划
# ══════════════════════════════════════════════════════════

class VisualAgent(BaseLLMAgent):
    """
    职责：为每张幻灯片规划视觉元素（图片搜索词、配色建议、图表类型）
    输入：content（ContentAgent输出）
    输出：在content中注入 _visual 字段
    """

    NAME = "VisualAgent"

    # 主题 → 配色方案映射
    STYLE_MAP = {
        "科技":   {"primary": "065A82", "accent": "02C39A", "mood": "ocean"},
        "商务":   {"primary": "1a1a2e", "accent": "e94560", "mood": "dark"},
        "学术":   {"primary": "2C3E50", "accent": "3498DB", "mood": "blue"},
        "医疗":   {"primary": "006D77", "accent": "83C5BE", "mood": "teal"},
        "教育":   {"primary": "F4A261", "accent": "E76F51", "mood": "warm"},
        "default":{"primary": "065A82", "accent": "02C39A", "mood": "ocean"},
    }

    def enrich(self, content: dict) -> dict:
        _log(self.NAME, "开始规划视觉元素")

        # 加载ClipMatcher（有sentence-transformers用语义匹配，否则降级）
        try:
            from clip_matcher import ClipMatcher
            matcher = ClipMatcher()
            use_clip = True
            _log(self.NAME, f"图文匹配模式: {matcher.mode}")
        except Exception:
            matcher  = None
            use_clip = False

        style_hint   = content.get("_meta", {}).get("style_hint", "专业商务")
        color_scheme = self._pick_color_scheme(style_hint)

        # 封面关键词
        if use_clip:
            cover_kw = matcher.match(content["title"])
        else:
            cover_kw = self._extract_keyword(content["title"])

        visuals = {
            "cover_keyword":     cover_kw,
            "section_keywords":  [],
            "color_scheme":      color_scheme,
            "chart_suggestions": [],
            "match_mode":        matcher.mode if use_clip else "keyword_dict",
        }

        for section in content["sections"]:
            if use_clip:
                kw = matcher.match(section["title"], section.get("points", []))
            else:
                kw = self._extract_keyword(section["title"])
            visuals["section_keywords"].append(kw)
            chart = self._suggest_chart(section)
            visuals["chart_suggestions"].append(chart)

        content["_visual"] = visuals
        _log(self.NAME, f"视觉规划完成: 配色={color_scheme['mood']}, "
                        f"匹配模式={visuals['match_mode']}, "
                        f"关键词={visuals['section_keywords']}")
        return content

    def _extract_keyword(self, text: str) -> str:
        """提取英文搜索关键词（给ImageAgent用）"""
        keyword_map = {
            "人工智能": "artificial intelligence", "AI": "artificial intelligence",
            "机器学习": "machine learning", "深度学习": "deep learning neural network",
            "数据": "data analytics visualization", "云计算": "cloud computing",
            "网络安全": "cybersecurity protection", "区块链": "blockchain",
            "Python": "python programming", "Web": "web development",
            "架构": "system architecture", "设计": "design blueprint",
            "规划": "planning strategy", "分析": "data analysis",
            "背景": "technology background", "概述": "overview concept",
            "应用": "application technology", "总结": "summary conclusion",
            "展望": "future technology", "评估": "evaluation assessment",
            "内容": "content creation", "视觉": "visual design",
            "多模态": "multimodal AI", "Agent": "AI agent robot",
            "大模型": "large language model", "生成": "AI generation",
        }
        for cn, en in keyword_map.items():
            if cn in text:
                return en
        if re.match(r'^[a-zA-Z\s]+$', text):
            return text
        return "technology professional"

    def _pick_color_scheme(self, style_hint: str) -> dict:
        for key in self.STYLE_MAP:
            if key in style_hint:
                return self.STYLE_MAP[key]
        return self.STYLE_MAP["default"]

    def _suggest_chart(self, section: dict) -> Optional[str]:
        """根据章节内容建议图表类型"""
        title = section.get("title", "")
        points_text = " ".join(section.get("points", []))
        combined = title + points_text

        if any(w in combined for w in ["对比", "比较", "优劣", "vs"]):
            return "comparison_table"
        if any(w in combined for w in ["流程", "步骤", "过程", "阶段"]):
            return "flowchart"
        if any(w in combined for w in ["趋势", "增长", "变化", "历史"]):
            return "line_chart"
        if any(w in combined for w in ["占比", "比例", "分布", "构成"]):
            return "pie_chart"
        if any(w in combined for w in ["架构", "系统", "模块", "组成"]):
            return "architecture_diagram"
        return None   # 无特定图表建议


# ══════════════════════════════════════════════════════════
# Agent 4：ReviewAgent — 质量评估 + 自反思
# ══════════════════════════════════════════════════════════

class ReviewAgent(BaseLLMAgent):
    """
    职责：对生成内容进行质量评估，不合格时触发重试
    输入：content（ContentAgent输出）
    输出：{
        passed: bool,
        score: float (0-10),
        issues: [str],
        suggestions: [str],
        content: dict  (可能是修正后的版本)
    }
    """

    NAME = "ReviewAgent"
    PASS_THRESHOLD = 6.0   # 评分低于此值触发重试

    def review(self, content: dict) -> dict:
        _log(self.NAME, "开始质量评估")

        # 规则检查（不需要LLM）
        rule_result = self._rule_check(content)

        # LLM深度评估（有API时）
        if self.has_api:
            llm_result = self._llm_review(content)
        else:
            llm_result = {"score": 7.0, "issues": [], "suggestions": []}

        # 合并结果
        all_issues = rule_result["issues"] + llm_result.get("issues", [])
        score = llm_result.get("score", 7.0)

        # 规则问题直接扣分
        score -= len(rule_result["issues"]) * 0.5
        score = max(0.0, min(10.0, score))

        passed = score >= self.PASS_THRESHOLD and len(rule_result["critical"]) == 0

        result = {
            "passed":      passed,
            "score":       round(score, 1),
            "issues":      all_issues,
            "suggestions": llm_result.get("suggestions", []),
            "critical":    rule_result["critical"],
            "content":     content,
        }

        _log(self.NAME, f"评估完成: 得分={result['score']}/10, "
                        f"通过={'✓' if passed else '✗'}, "
                        f"问题数={len(all_issues)}")

        if result["critical"]:
            _log(self.NAME, f"严重问题: {result['critical']}")

        return result

    def _rule_check(self, content: dict) -> dict:
        """规则检查（快速、确定性）"""
        issues   = []
        critical = []

        # 检查必需字段
        for field in ["title", "subtitle", "sections", "conclusion"]:
            if not content.get(field):
                critical.append(f"缺少必需字段: {field}")

        sections = content.get("sections", [])

        # 检查章节数量
        if len(sections) < 2:
            critical.append(f"章节数过少({len(sections)}个)，至少需要2个")
        elif len(sections) < 3:
            issues.append("章节数偏少，建议3个以上")

        # 检查每个章节
        for i, s in enumerate(sections):
            if not s.get("title"):
                critical.append(f"章节{i+1}缺少标题")
            points = s.get("points", [])
            if len(points) < 2:
                critical.append(f"章节'{s.get('title','?')}'要点过少({len(points)}个)")
            elif len(points) < 3:
                issues.append(f"章节'{s.get('title','?')}'要点偏少，建议3-5个")

            # 检查要点是否过短（可能是占位符）
            short_points = [p for p in points if len(p) < 5]
            if short_points:
                issues.append(f"章节'{s.get('title','?')}'存在过短要点: {short_points}")

        # 检查标题长度
        if len(content.get("title", "")) > 40:
            issues.append("主标题过长，建议控制在20字以内")

        # 检查结语
        if len(content.get("conclusion", "")) < 10:
            issues.append("结语内容过短")

        return {"issues": issues, "critical": critical}

    def _llm_review(self, content: dict) -> dict:
        """LLM深度评估"""
        system = (
            "你是一位PPT内容质量专家，负责客观评估演示文稿内容质量。"
            "只返回JSON，不含其他文字。"
        )

        # 构造简洁的内容摘要（节省token）
        summary = {
            "title":    content["title"],
            "sections": [
                {"title": s["title"], "point_count": len(s.get("points", []))}
                for s in content["sections"]
            ],
            "conclusion_len": len(content.get("conclusion", ""))
        }

        prompt = f"""评估以下PPT内容质量：
{json.dumps(summary, ensure_ascii=False, indent=2)}

从以下维度评分（总分10分）：
- 逻辑结构（0-3分）：章节是否层层递进，主题是否清晰
- 内容完整性（0-3分）：章节数量和要点是否充足
- 专业性（0-2分）：标题和内容是否专业规范
- 可读性（0-2分）：是否简洁易懂

返回JSON：
{{
  "score": 8.5,
  "dimensions": {{
    "logic": 2.5,
    "completeness": 2.8,
    "professionalism": 1.8,
    "readability": 1.4
  }},
  "issues": ["问题描述1", "问题描述2"],
  "suggestions": ["改进建议1", "改进建议2"]
}}"""

        raw  = self._chat(prompt, system)
        data = self._parse_json(raw)
        if data and "score" in data:
            return data
        return {"score": 7.0, "issues": [], "suggestions": []}


# ══════════════════════════════════════════════════════════
# 工作流编排器
# ══════════════════════════════════════════════════════════

class AgentWorkflow:
    """
    多Agent协同工作流编排器

    使用方法：
        workflow = AgentWorkflow()
        result = workflow.run("人工智能", requirements="侧重应用案例")
        # result["content"]  → 最终内容（传给PPTBuilder）
        # result["report"]   → 工作流执行报告
    """

    MAX_RETRY = 2   # ReviewAgent不通过时最多重试次数

    def __init__(self):
        self.planner = PlannerAgent()
        self.content = ContentAgent()
        self.visual  = VisualAgent()
        self.review  = ReviewAgent()

    def run(self, topic: str, requirements: str = None) -> dict:
        """
        执行完整的多Agent工作流

        返回：
            {
              "content":  dict,   # 最终内容（直接传给PPTBuilder）
              "report":   dict,   # 执行报告（日志/评分/耗时）
              "success":  bool,
            }
        """
        t_start = time.time()
        report  = {
            "topic":    topic,
            "provider": API_PROVIDER,
            "steps":    [],
            "retries":  0,
        }

        _log("Workflow", f"{'='*40}")
        _log("Workflow", f"开始执行多Agent工作流: {topic}")
        _log("Workflow", f"API提供商: {API_PROVIDER}")
        _log("Workflow", f"{'='*40}")

        try:
            # ── Step 1: PlannerAgent ──
            t = time.time()
            plan = self.planner.plan(topic, requirements)
            report["steps"].append({
                "agent": "PlannerAgent",
                "status": "success",
                "time": round(time.time() - t, 2),
                "outline_count": len(plan.get("outline", []))
            })

            # ── Step 2 & 4: ContentAgent + ReviewAgent（带重试）──
            content = None
            review_result = None

            for attempt in range(self.MAX_RETRY + 1):
                # Step 2: ContentAgent
                t = time.time()
                content = self.content.generate(plan)
                report["steps"].append({
                    "agent":   "ContentAgent",
                    "attempt": attempt + 1,
                    "status":  "success",
                    "time":    round(time.time() - t, 2),
                })

                # Step 3: VisualAgent（不影响重试逻辑）
                t = time.time()
                content = self.visual.enrich(content)
                report["steps"].append({
                    "agent":  "VisualAgent",
                    "status": "success",
                    "time":   round(time.time() - t, 2),
                })

                # Step 4: ReviewAgent
                t = time.time()
                review_result = self.review.review(content)
                report["steps"].append({
                    "agent":   "ReviewAgent",
                    "attempt": attempt + 1,
                    "status":  "success",
                    "score":   review_result["score"],
                    "passed":  review_result["passed"],
                    "issues":  review_result["issues"],
                    "time":    round(time.time() - t, 2),
                })

                if review_result["passed"]:
                    _log("Workflow", f"✓ 质量检查通过（第{attempt+1}次，得分{review_result['score']}）")
                    break
                elif attempt < self.MAX_RETRY:
                    report["retries"] += 1
                    _log("Workflow",
                         f"✗ 质量检查未通过（得分{review_result['score']}），"
                         f"第{attempt+1}次重试...")
                    # 将问题反馈给PlannerAgent重新规划
                    plan = self._refine_plan(plan, review_result)
                else:
                    _log("Workflow",
                         f"⚠ 已达最大重试次数，使用当前结果（得分{review_result['score']}）")

            total_time = round(time.time() - t_start, 2)
            report["total_time"]   = total_time
            report["final_score"]  = review_result["score"] if review_result else 0
            report["final_passed"] = review_result["passed"] if review_result else False

            _log("Workflow", f"{'='*40}")
            _log("Workflow", f"工作流完成！总耗时: {total_time}s")
            _log("Workflow", f"最终评分: {report['final_score']}/10")
            _log("Workflow", f"重试次数: {report['retries']}")
            _log("Workflow", f"{'='*40}")

            return {
                "content": content,
                "report":  report,
                "success": True,
            }

        except Exception as e:
            _log("Workflow", f"工作流异常: {e}")
            report["error"] = str(e)
            return {
                "content": None,
                "report":  report,
                "success": False,
            }

    def _refine_plan(self, plan: dict, review_result: dict) -> dict:
        """
        根据ReviewAgent的反馈修正PlannerAgent的规划
        简单策略：为每个章节补充更多关键点
        """
        issues      = review_result.get("issues", [])
        suggestions = review_result.get("suggestions", [])
        _log("Workflow", f"根据反馈修正规划: {issues[:2]}")

        # 如果章节要点不足，补充
        for item in plan.get("outline", []):
            if len(item.get("key_points", [])) < 4:
                item["key_points"].append(f"{item['title']}的深入分析与拓展")

        # 将审查问题附加到每个章节的提示中
        if suggestions:
            plan["_review_feedback"] = suggestions[:2]

        return plan

