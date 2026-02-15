"""
内容生成模块 - v3.1
新增: DeepSeek API 支持（兼容OpenAI SDK）

路由优先级：
  1. 预设内容（命中则直接返回，最快）
  2. Multi-Agent工作流（AGENT_MODE="multi"，质量最高）
  3. 单次LLM生成（AGENT_MODE="simple"，速度均衡）
  4. 后备模板（API失败兜底）
"""

import json
import re
from data.content_database import get_content, get_available_topics
from config import (
    API_PROVIDER, AGENT_MODE,
    OPENAI_API_KEY, OPENAI_MODEL, OPENAI_TEMPERATURE, OPENAI_MAX_TOKENS,
    ANTHROPIC_API_KEY, CLAUDE_MODEL, CLAUDE_TEMPERATURE, CLAUDE_MAX_TOKENS,
    DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL,
    DEEPSEEK_TEMPERATURE, DEEPSEEK_MAX_TOKENS,
    ENABLE_LOGGING, LOG_TOKENS, LOG_COST,
)


def _log(msg):
    if ENABLE_LOGGING:
        print(msg)


class ContentGenerator:
    """
    内容生成器 v3.1
    支持 OpenAI / Claude / DeepSeek / 预设内容 / 多Agent工作流
    """

    def __init__(self):
        self.provider   = API_PROVIDER
        self.agent_mode = AGENT_MODE
        self._init_client()

    def _init_client(self):
        self._openai_client    = None
        self._anthropic_client = None
        self._deepseek_client  = None

        if self.provider == "openai" and OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=OPENAI_API_KEY)
                _log("[配置] OpenAI 客户端初始化成功")
            except ImportError:
                _log("[警告] openai 包未安装: pip install openai")

        elif self.provider == "claude" and ANTHROPIC_API_KEY:
            try:
                import anthropic
                self._anthropic_client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
                _log("[配置] Claude 客户端初始化成功")
            except ImportError:
                _log("[警告] anthropic 包未安装: pip install anthropic")

        elif self.provider == "deepseek" and DEEPSEEK_API_KEY:
            try:
                from openai import OpenAI   # DeepSeek兼容OpenAI SDK
                self._deepseek_client = OpenAI(
                    api_key=DEEPSEEK_API_KEY,
                    base_url=DEEPSEEK_BASE_URL,
                )
                _log(f"[配置] DeepSeek 客户端初始化成功 ({DEEPSEEK_MODEL})")
            except ImportError:
                _log("[警告] openai 包未安装: pip install openai")

    # ══════════════════════════════════════════
    # 公共接口
    # ══════════════════════════════════════════

    def generate(self, topic: str, user_requirements: str = None) -> dict:
        # 1. 预设内容优先
        preset = get_content(topic)
        if preset:
            _log(f"[路由] 预设命中: {topic}")
            return preset

        # 2. 根据AGENT_MODE路由
        if self.agent_mode == "multi":
            _log(f"[路由] Multi-Agent工作流: {topic}")
            return self._route_multi_agent(topic, user_requirements)
        elif self.provider in ("openai", "claude", "deepseek"):
            _log(f"[路由] 单次LLM生成: {topic} ({self.provider})")
            return self._route_single_llm(topic, user_requirements)
        else:
            available = get_available_topics()
            raise ValueError(
                f"主题 '{topic}' 不在预设列表中。\n"
                f"可用预设主题: {available}\n"
                f"如需任意主题，请在 config.py 设置 API_PROVIDER 并填入 Key。"
            )

    # ══════════════════════════════════════════
    # Multi-Agent路由
    # ══════════════════════════════════════════

    def _route_multi_agent(self, topic: str, user_requirements: str = None) -> dict:
        try:
            from agent_workflow import AgentWorkflow
            result = AgentWorkflow().run(topic, requirements=user_requirements)
            if result["success"] and result["content"]:
                content = result["content"]
                if "_meta" not in content:
                    content["_meta"] = {}
                content["_meta"]["workflow_report"] = result["report"]
                content["_meta"]["final_score"]     = result["report"].get("final_score", 0)
                _log(f"[Multi-Agent] 生成成功，得分: {result['report'].get('final_score')}/10")
                return content
            else:
                _log("[Multi-Agent] 工作流失败，降级到单次LLM")
                return self._route_single_llm(topic, user_requirements)
        except Exception as e:
            _log(f"[Multi-Agent] 异常: {e}，降级到单次LLM")
            return self._route_single_llm(topic, user_requirements)

    # ══════════════════════════════════════════
    # 单次LLM路由
    # ══════════════════════════════════════════

    def _route_single_llm(self, topic: str, user_requirements: str = None) -> dict:
        if self.provider == "openai" and self._openai_client:
            return self._generate_with_openai_sdk(
                self._openai_client, topic, user_requirements,
                OPENAI_MODEL, OPENAI_TEMPERATURE, OPENAI_MAX_TOKENS,
                provider_name="OpenAI"
            )
        elif self.provider == "claude" and self._anthropic_client:
            return self._generate_claude(topic, user_requirements)
        elif self.provider == "deepseek" and self._deepseek_client:
            return self._generate_with_openai_sdk(
                self._deepseek_client, topic, user_requirements,
                DEEPSEEK_MODEL, DEEPSEEK_TEMPERATURE, DEEPSEEK_MAX_TOKENS,
                provider_name="DeepSeek"
            )
        else:
            _log("[警告] API未配置，使用后备内容")
            return self._fallback_content(topic)

    def _generate_with_openai_sdk(self, client, topic, user_requirements,
                                   model, temperature, max_tokens,
                                   provider_name="OpenAI") -> dict:
        """通用OpenAI SDK调用（OpenAI和DeepSeek共用）"""
        _log(f"[{provider_name}] 生成: {topic} | {model}")
        try:
            prompt = self._build_prompt(topic, user_requirements)
            resp   = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self._system_prompt()},
                    {"role": "user",   "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            raw     = resp.choices[0].message.content
            content = self._parse_response(raw)
            if LOG_TOKENS:
                u = resp.usage
                _log(f"[{provider_name}] Tokens: {u.prompt_tokens}+{u.completion_tokens}")
            if LOG_COST and provider_name == "DeepSeek":
                # DeepSeek-V3 定价: input $0.27/1M, output $1.10/1M（2025年）
                cost = u.prompt_tokens * 0.00000027 + u.completion_tokens * 0.0000011
                _log(f"[DeepSeek] 估算成本: ¥{cost*7.2:.4f} 元")
            return content
        except Exception as e:
            _log(f"[{provider_name}] 失败: {e}")
            return self._fallback_content(topic)

    def _generate_claude(self, topic: str, user_requirements: str = None) -> dict:
        _log(f"[Claude] 生成: {topic} | {CLAUDE_MODEL}")
        try:
            prompt = self._build_prompt(topic, user_requirements)
            resp   = self._anthropic_client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=CLAUDE_MAX_TOKENS,
                system=self._system_prompt(),
                messages=[{"role": "user", "content": prompt}],
                temperature=CLAUDE_TEMPERATURE,
            )
            raw     = resp.content[0].text
            content = self._parse_response(raw)
            if LOG_TOKENS:
                u = resp.usage
                _log(f"[Claude] Tokens: {u.input_tokens}+{u.output_tokens}")
            return content
        except Exception as e:
            _log(f"[Claude] 失败: {e}")
            return self._fallback_content(topic)

    # ══════════════════════════════════════════
    # Prompt构建 & 解析
    # ══════════════════════════════════════════

    def _system_prompt(self) -> str:
        return (
            "你是一位资深咨询顾问，擅长制作清晰、有说服力的演示文稿。"
            "只返回合法的JSON，不含任何markdown标记或额外说明。"
        )

    def _build_prompt(self, topic: str, user_requirements: str = None) -> str:
        prompt = f'请为主题"{topic}"生成一个专业PPT内容大纲。\n\n'
        prompt += "基本要求：\n- 3个核心内容章节\n- 每章节4个要点，每条15-30字\n- 内容专业、逻辑清晰\n- 语言：中文"
        if user_requirements:
            prompt += f"\n\n用户补充要求：\n{user_requirements}"
        prompt += """

严格按照此JSON格式返回：
{
  "title": "PPT主标题",
  "subtitle": "副标题",
  "sections": [
    {"title": "章节一标题", "points": ["要点1", "要点2", "要点3", "要点4"]},
    {"title": "章节二标题", "points": ["要点1", "要点2", "要点3", "要点4"]},
    {"title": "章节三标题", "points": ["要点1", "要点2", "要点3", "要点4"]}
  ],
  "conclusion": "一句话总结"
}"""
        return prompt

    def _parse_response(self, text: str) -> dict:
        cleaned = re.sub(r'```(?:json)?\s*', '', text).strip()
        match   = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if match:
            cleaned = match.group(0)
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            _log(f"[解析] JSON解析失败: {e}")
            raise ValueError("API返回格式错误，请重试")
        for f in ["title", "subtitle", "sections", "conclusion"]:
            if f not in data:
                raise ValueError(f"API返回缺少字段: {f}")
        return data

    def _fallback_content(self, topic: str) -> dict:
        return {
            "title":    topic,
            "subtitle": "演示文稿",
            "sections": [
                {
                    "title": "背景与概述",
                    "points": [
                        f"{topic}的基本概念与定义",
                        "当前发展现状与趋势分析",
                        "主要应用场景介绍",
                        "本次演讲的结构安排"
                    ]
                },
                {
                    "title": "核心内容",
                    "points": [
                        "关键技术原理与核心方法",
                        "典型案例分析与实践经验",
                        "优势与挑战对比分析",
                        "实施过程中的注意事项"
                    ]
                },
                {
                    "title": "总结与展望",
                    "points": [
                        "主要成果与核心贡献总结",
                        "现存不足与改进方向",
                        "未来发展趋势预测",
                        "对相关领域的影响与意义"
                    ]
                }
            ],
            "conclusion": f"{topic}具有重要的研究价值与广阔的应用前景，值得持续深入探索。"
        }