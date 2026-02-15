"""
配置文件模板 - config.example.py

使用方法:
  1. 复制本文件并重命名为 config.py
  2. 填入你自己的 API Key
  3. 启动后端: python app.py
"""

import os

OUTPUT_DIR = "output"

# ── API提供商（选一个填Key）──────────────────
# 可选: "deepseek" / "openai" / "claude" / "none"
API_PROVIDER = "deepseek"

# ── DeepSeek（推荐，性价比最高）──────────────
DEEPSEEK_API_KEY     = "your-deepseek-api-key-here"
DEEPSEEK_BASE_URL    = "https://api.deepseek.com"
DEEPSEEK_MODEL       = "deepseek-chat"
DEEPSEEK_TEMPERATURE = 0.7
DEEPSEEK_MAX_TOKENS  = 3000

# ── OpenAI（可选）────────────────────────────
OPENAI_API_KEY     = ""
OPENAI_MODEL       = "gpt-4o"
OPENAI_TEMPERATURE = 0.7
OPENAI_MAX_TOKENS  = 3000

# ── Anthropic Claude（可选）──────────────────
ANTHROPIC_API_KEY  = ""
CLAUDE_MODEL       = "claude-3-5-sonnet-20241022"
CLAUDE_TEMPERATURE = 0.7
CLAUDE_MAX_TOKENS  = 3000

# ── 图片Agent ─────────────────────────────────
USE_IMAGE_AGENT     = True
UNSPLASH_ACCESS_KEY = "your-unsplash-access-key-here"
UNSPLASH_BASE_URL   = "https://api.unsplash.com"
IMAGE_CACHE_DIR     = "image_cache"

# ── Agent工作流 ───────────────────────────────
AGENT_MODE   = "multi"
PROMPT_STYLE = "professional"

# ── 日志 ──────────────────────────────────────
ENABLE_LOGGING = True
LOG_TOKENS     = True
LOG_COST       = True

# ── 兼容 ──────────────────────────────────────
USE_GPT4   = API_PROVIDER == "openai"
USE_CLAUDE = API_PROVIDER == "claude"

def get_active_provider():
    if API_PROVIDER == "openai":
        return {"name": "OpenAI", "model": OPENAI_MODEL, "configured": bool(OPENAI_API_KEY)}
    elif API_PROVIDER == "claude":
        return {"name": "Anthropic Claude", "model": CLAUDE_MODEL, "configured": bool(ANTHROPIC_API_KEY)}
    elif API_PROVIDER == "deepseek":
        return {"name": "DeepSeek", "model": DEEPSEEK_MODEL, "configured": bool(DEEPSEEK_API_KEY)}
    else:
        return {"name": "预设内容模式", "model": None, "configured": True}