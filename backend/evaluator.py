"""
评估模块 - v1.0
论文实验数据生成器

包含四类评估：
  1. ROUGE评分       — 生成文本质量（词汇重叠度）
  2. 结构质量评分     — 规则化指标（字数/逻辑/完整性）
  3. 对比实验        — 多Agent vs 单次LLM
  4. 用户主观评分     — 5维度问卷 + 可视化

使用方法：
  直接运行 run_eval.py 即可，不需要单独调用本模块
"""

import json
import time
import re
from collections import Counter
from typing import Optional


# ══════════════════════════════════════════════════════════
# 1. ROUGE评分（不依赖外部库，手动实现）
# ══════════════════════════════════════════════════════════

class RougeScorer:
    """
    手动实现ROUGE-1和ROUGE-2
    不需要安装rouge库，避免依赖问题

    ROUGE-1: 单词级别的重叠度
    ROUGE-2: 二元组（bigram）级别的重叠度
    """

    def _tokenize(self, text: str) -> list:
        """中文分词（字级别）+ 英文词级别"""
        # 提取所有中文字符和英文单词
        tokens = []
        # 中文字符按字切分
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                tokens.append(char)
        # 英文单词
        english = re.findall(r'[a-zA-Z]+', text.lower())
        tokens.extend(english)
        return tokens

    def _get_ngrams(self, tokens: list, n: int) -> Counter:
        ngrams = [tuple(tokens[i:i+n]) for i in range(len(tokens)-n+1)]
        return Counter(ngrams)

    def score(self, hypothesis: str, reference: str) -> dict:
        """
        计算hypothesis相对于reference的ROUGE分数

        参数:
            hypothesis: 系统生成的文本
            reference:  参考文本（人工标注或高质量模板）

        返回:
            {"rouge1": {"p":..,"r":..,"f":..}, "rouge2": {...}}
        """
        hyp_tokens = self._tokenize(hypothesis)
        ref_tokens = self._tokenize(reference)

        results = {}
        for n, name in [(1, "rouge1"), (2, "rouge2")]:
            hyp_ngrams = self._get_ngrams(hyp_tokens, n)
            ref_ngrams = self._get_ngrams(ref_tokens, n)

            overlap = sum((hyp_ngrams & ref_ngrams).values())
            hyp_total = sum(hyp_ngrams.values())
            ref_total = sum(ref_ngrams.values())

            precision = overlap / hyp_total if hyp_total > 0 else 0
            recall    = overlap / ref_total if ref_total > 0 else 0
            f1 = (2 * precision * recall / (precision + recall)
                  if (precision + recall) > 0 else 0)

            results[name] = {
                "p": round(precision, 4),
                "r": round(recall, 4),
                "f": round(f1, 4),
            }
        return results

    def score_content(self, content: dict, reference: dict) -> dict:
        """
        对整个PPT内容计算ROUGE分数

        将content所有文本拼接后与reference对比
        """
        def extract_text(c):
            parts = [c.get("title",""), c.get("subtitle","")]
            for s in c.get("sections", []):
                parts.append(s.get("title",""))
                parts.extend(s.get("points", []))
            parts.append(c.get("conclusion",""))
            return " ".join(parts)

        hyp_text = extract_text(content)
        ref_text = extract_text(reference)
        return self.score(hyp_text, ref_text)



# ══════════════════════════════════════════════════════════
# 1b. BLEU评分（手动实现，不依赖nltk）
# ══════════════════════════════════════════════════════════

class BleuScorer:
    """
    手动实现BLEU-1到BLEU-4
    不需要安装nltk，避免依赖问题

    BLEU-1: 1元组精确度
    BLEU-2: 2元组精确度（几何平均）
    BLEU-4: 1-4元组加权几何平均（标准BLEU）
    """

    def _tokenize(self, text: str) -> list:
        """与RougeScorer保持一致的分词方式"""
        tokens = []
        for char in text:
            if '\u4e00' <= char <= '\u9fff':
                tokens.append(char)
        english = re.findall(r'[a-zA-Z]+', text.lower())
        tokens.extend(english)
        return tokens

    def _get_ngrams(self, tokens: list, n: int) -> Counter:
        return Counter(tuple(tokens[i:i+n]) for i in range(len(tokens)-n+1))

    def _modified_precision(self, hyp_tokens: list,
                             ref_tokens: list, n: int) -> float:
        """修正的n元组精确度"""
        hyp_ngrams = self._get_ngrams(hyp_tokens, n)
        ref_ngrams = self._get_ngrams(ref_tokens, n)

        if not hyp_ngrams:
            return 0.0

        clipped = {ng: min(cnt, ref_ngrams[ng])
                   for ng, cnt in hyp_ngrams.items()}
        return sum(clipped.values()) / sum(hyp_ngrams.values())

    def _brevity_penalty(self, hyp_len: int, ref_len: int) -> float:
        """简短惩罚因子BP"""
        if hyp_len >= ref_len:
            return 1.0
        if hyp_len == 0:
            return 0.0
        import math
        return math.exp(1 - ref_len / hyp_len)

    def score(self, hypothesis: str, reference: str,
              max_n: int = 4) -> dict:
        """
        计算BLEU分数

        参数:
            hypothesis: 系统生成文本
            reference:  参考文本
            max_n:      最大n元组阶数（默认4）

        返回:
            {
              "bleu1": 0.xxxx,
              "bleu2": 0.xxxx,
              "bleu4": 0.xxxx,
              "bp":    0.xxxx,   # 简短惩罚
              "precisions": [p1, p2, p3, p4]
            }
        """
        import math

        hyp_tokens = self._tokenize(hypothesis)
        ref_tokens = self._tokenize(reference)

        bp = self._brevity_penalty(len(hyp_tokens), len(ref_tokens))

        precisions = []
        for n in range(1, max_n + 1):
            p = self._modified_precision(hyp_tokens, ref_tokens, n)
            precisions.append(p)

        # BLEU-1
        bleu1 = bp * precisions[0] if precisions[0] > 0 else 0.0

        # BLEU-2（1-2元组几何平均）
        if len(precisions) >= 2 and all(p > 0 for p in precisions[:2]):
            bleu2 = bp * math.exp(
                sum(math.log(p) for p in precisions[:2]) / 2
            )
        else:
            bleu2 = 0.0

        # BLEU-4（1-4元组等权重几何平均）
        if len(precisions) >= 4 and all(p > 0 for p in precisions[:4]):
            bleu4 = bp * math.exp(
                sum(math.log(p) for p in precisions[:4]) / 4
            )
        else:
            bleu4 = 0.0

        return {
            "bleu1":      round(bleu1, 4),
            "bleu2":      round(bleu2, 4),
            "bleu4":      round(bleu4, 4),
            "bp":         round(bp, 4),
            "precisions": [round(p, 4) for p in precisions],
        }

    def score_content(self, content: dict, reference: dict) -> dict:
        """对整个PPT内容计算BLEU分数"""
        def extract_text(c):
            parts = [c.get("title",""), c.get("subtitle","")]
            for s in c.get("sections", []):
                parts.append(s.get("title",""))
                parts.extend(s.get("points", []))
            parts.append(c.get("conclusion",""))
            return " ".join(parts)

        hyp_text = extract_text(content)
        ref_text = extract_text(reference)
        return self.score(hyp_text, ref_text)

# ══════════════════════════════════════════════════════════
# 2. 结构质量评分（规则化，不需要LLM）
# ══════════════════════════════════════════════════════════

class StructureEvaluator:
    """
    基于规则的结构质量评分
    满分100分，7个维度
    """

    def evaluate(self, content: dict) -> dict:
        scores = {}
        details = {}

        # 维度1: 章节完整性（0-20分）
        sections = content.get("sections", [])
        n = len(sections)
        if n >= 3:
            scores["completeness"] = 20
        elif n == 2:
            scores["completeness"] = 14
        else:
            scores["completeness"] = 5
        details["completeness"] = f"{n}个章节"

        # 维度2: 要点充实度（0-20分）
        all_points = [p for s in sections for p in s.get("points", [])]
        avg_points = len(all_points) / max(n, 1)
        if avg_points >= 4:
            scores["point_richness"] = 20
        elif avg_points >= 3:
            scores["point_richness"] = 15
        else:
            scores["point_richness"] = 8
        details["point_richness"] = f"平均每章{avg_points:.1f}个要点"

        # 维度3: 内容长度（0-20分）— 每条要点平均字数
        avg_len = (sum(len(p) for p in all_points) / max(len(all_points), 1))
        if avg_len >= 15:
            scores["content_length"] = 20
        elif avg_len >= 10:
            scores["content_length"] = 14
        else:
            scores["content_length"] = 6
        details["content_length"] = f"要点平均{avg_len:.0f}字"

        # 维度4: 标题质量（0-15分）
        title = content.get("title", "")
        subtitle = content.get("subtitle", "")
        t_score = 0
        if 4 <= len(title) <= 30: t_score += 8
        if len(subtitle) >= 8: t_score += 7
        scores["title_quality"] = t_score
        details["title_quality"] = f"标题{len(title)}字，副标题{len(subtitle)}字"

        # 维度5: 结语质量（0-10分）
        conclusion = content.get("conclusion", "")
        if len(conclusion) >= 20:
            scores["conclusion"] = 10
        elif len(conclusion) >= 10:
            scores["conclusion"] = 6
        else:
            scores["conclusion"] = 2
        details["conclusion"] = f"结语{len(conclusion)}字"

        # 维度6: 章节标题多样性（0-10分）— 避免重复
        titles = [s.get("title","") for s in sections]
        unique_ratio = len(set(titles)) / max(len(titles), 1)
        scores["diversity"] = round(unique_ratio * 10)
        details["diversity"] = f"标题唯一率{unique_ratio:.0%}"

        # 维度7: 无空内容（0-5分）
        empty = sum(1 for p in all_points if len(p.strip()) < 3)
        scores["no_empty"] = 5 if empty == 0 else max(0, 5 - empty * 2)
        details["no_empty"] = f"{empty}个过短要点"

        total = sum(scores.values())
        return {
            "total":      total,
            "max":        100,
            "percentage": f"{total}%",
            "dimensions": scores,
            "details":    details,
            "grade":      self._grade(total),
        }

    def _grade(self, score: int) -> str:
        if score >= 90: return "优秀"
        if score >= 75: return "良好"
        if score >= 60: return "合格"
        return "待改进"


# ══════════════════════════════════════════════════════════
# 3. 对比实验：多Agent vs 单次LLM
# ══════════════════════════════════════════════════════════

class ComparisonEvaluator:
    """
    对比实验评估器
    测试同一主题下多Agent工作流 vs 单次LLM的差异
    """

    def __init__(self):
        self.rouge     = RougeScorer()
        self.structure = StructureEvaluator()

    def run_comparison(self, topic: str,
                       requirements: str = None) -> dict:
        """
        对同一主题分别用两种方式生成，对比结果

        返回对比报告字典
        """
        print(f"\n{'='*50}")
        print(f"对比实验: {topic}")
        print(f"{'='*50}")

        results = {}

        # ── 方法A: 多Agent工作流 ──
        print("\n[方法A] 多Agent工作流...")
        t0 = time.time()
        try:
            import os
            os.environ["AGENT_MODE"] = "multi"
            # 动态重新加载config确保AGENT_MODE生效
            from importlib import reload
            import config as cfg_mod
            cfg_mod.AGENT_MODE = "multi"

            from agent_workflow import AgentWorkflow
            wf_result = AgentWorkflow().run(topic, requirements)
            content_multi = wf_result["content"]
            report        = wf_result["report"]

            results["multi_agent"] = {
                "method":        "多Agent工作流",
                "time_sec":      round(time.time() - t0, 2),
                "structure":     self.structure.evaluate(content_multi),
                "review_score":  report.get("final_score", 0),
                "retries":       report.get("retries", 0),
                "agent_steps":   len(report.get("steps", [])),
                "content":       content_multi,
            }
            print(f"  完成，耗时{results['multi_agent']['time_sec']}s，"
                  f"结构分={results['multi_agent']['structure']['total']}")
        except Exception as e:
            print(f"  失败: {e}")
            results["multi_agent"] = {"error": str(e)}

        # ── 方法B: 单次LLM ──
        print("\n[方法B] 单次LLM生成...")
        t0 = time.time()
        try:
            import config as cfg_mod
            cfg_mod.AGENT_MODE = "simple"

            from content_generator import ContentGenerator
            gen = ContentGenerator()
            gen.agent_mode = "simple"
            content_single = gen._route_single_llm(topic, requirements)

            results["single_llm"] = {
                "method":    "单次LLM",
                "time_sec":  round(time.time() - t0, 2),
                "structure": self.structure.evaluate(content_single),
                "content":   content_single,
            }
            print(f"  完成，耗时{results['single_llm']['time_sec']}s，"
                  f"结构分={results['single_llm']['structure']['total']}")
        except Exception as e:
            print(f"  失败: {e}")
            results["single_llm"] = {"error": str(e)}

        # ── ROUGE对比（以单次LLM结果为reference）──
        if "content" in results.get("multi_agent", {}) and \
           "content" in results.get("single_llm", {}):
            rouge = self.rouge.score_content(
                results["multi_agent"]["content"],
                results["single_llm"]["content"]
            )
            results["rouge_comparison"] = rouge

        # ── 汇总差异 ──
        results["summary"] = self._summarize(results)
        return results

    def _summarize(self, results: dict) -> dict:
        ma = results.get("multi_agent", {})
        sl = results.get("single_llm", {})

        if "error" in ma or "error" in sl:
            return {"error": "部分实验失败"}

        ma_struct = ma.get("structure", {}).get("total", 0)
        sl_struct = sl.get("structure", {}).get("total", 0)
        improvement = ma_struct - sl_struct

        return {
            "structure_improvement": improvement,
            "time_overhead_sec":     round(ma.get("time_sec", 0) -
                                           sl.get("time_sec", 0), 2),
            "multi_agent_score":     ma_struct,
            "single_llm_score":      sl_struct,
            "verdict": (
                f"多Agent工作流结构质量提升 {improvement} 分，"
                f"耗时增加 {round(ma.get('time_sec',0) - sl.get('time_sec',0), 1)}s"
            )
        }


# ══════════════════════════════════════════════════════════
# 4. 用户主观评分问卷
# ══════════════════════════════════════════════════════════

class UserEvaluator:
    """
    用户主观评分收集器
    5个维度，每项1-5分，终端交互式输入
    """

    DIMENSIONS = [
        ("content_quality",   "内容质量",   "生成的文字内容是否专业、准确、有价值？"),
        ("logic_structure",   "逻辑结构",   "PPT章节安排是否合理、层次是否清晰？"),
        ("visual_design",     "视觉设计",   "PPT配色、布局是否美观、专业？"),
        ("practical_value",   "实用价值",   "生成的PPT是否可以直接使用或稍作修改后使用？"),
        ("overall_satisfy",   "整体满意度", "综合来看，您对这个PPT生成系统的满意程度？"),
    ]

    def collect(self, topic: str = "", method: str = "多Agent") -> dict:
        """交互式收集用户评分"""
        print(f"\n{'='*50}")
        print(f"用户评分问卷 | 主题: {topic} | 方法: {method}")
        print("请为以下各项打分（1=很差，2=较差，3=一般，4=较好，5=很好）")
        print(f"{'='*50}")

        scores = {}
        for key, name, question in self.DIMENSIONS:
            while True:
                try:
                    val = int(input(f"\n{name}: {question}\n评分(1-5): "))
                    if 1 <= val <= 5:
                        scores[key] = val
                        break
                    else:
                        print("请输入1到5之间的整数")
                except ValueError:
                    print("请输入数字")

        avg = sum(scores.values()) / len(scores)
        return {
            "topic":      topic,
            "method":     method,
            "scores":     scores,
            "average":    round(avg, 2),
            "percentage": f"{avg/5*100:.0f}%",
            "dimensions": {
                self.DIMENSIONS[i][1]: v
                for i, (k, _, _) in enumerate(self.DIMENSIONS)
                for kk, v in scores.items() if kk == k
            }
        }

    def collect_batch(self, n_evaluators: int = 3,
                      topic: str = "", method: str = "多Agent") -> dict:
        """批量收集多个评估者的评分"""
        all_scores = []
        for i in range(n_evaluators):
            print(f"\n── 评估者 {i+1}/{n_evaluators} ──")
            result = self.collect(topic, method)
            all_scores.append(result)

        # 汇总统计
        avg_by_dim = {}
        for key, name, _ in self.DIMENSIONS:
            vals = [r["scores"][key] for r in all_scores]
            avg_by_dim[name] = {
                "mean": round(sum(vals)/len(vals), 2),
                "min":  min(vals),
                "max":  max(vals),
            }

        overall_avg = sum(r["average"] for r in all_scores) / len(all_scores)
        return {
            "evaluator_count": n_evaluators,
            "topic":           topic,
            "method":          method,
            "overall_average": round(overall_avg, 2),
            "by_dimension":    avg_by_dim,
            "raw_scores":      all_scores,
        }


# ══════════════════════════════════════════════════════════
# 5. 报告生成器
# ══════════════════════════════════════════════════════════

class EvalReporter:
    """将评估结果格式化为论文可用的数据表格"""

    def print_comparison_table(self, results: dict):
        """打印对比实验结果表格"""
        ma = results.get("multi_agent", {})
        sl = results.get("single_llm", {})
        sm = results.get("summary", {})
        rouge = results.get("rouge_comparison", {})

        print(f"\n{'='*60}")
        print("实验结果对比表")
        print(f"{'='*60}")
        print(f"{'指标':<20} {'多Agent工作流':>15} {'单次LLM':>12}")
        print(f"{'-'*50}")

        if "structure" in ma and "structure" in sl:
            print(f"{'结构质量评分':<20} "
                  f"{ma['structure']['total']:>12}/100 "
                  f"{sl['structure']['total']:>9}/100")
            print(f"{'等级':<20} "
                  f"{ma['structure']['grade']:>15} "
                  f"{sl['structure']['grade']:>12}")

        print(f"{'ReviewAgent评分':<20} "
              f"{ma.get('review_score','N/A'):>14} "
              f"{'N/A':>12}")
        print(f"{'生成耗时(s)':<20} "
              f"{ma.get('time_sec','N/A'):>15} "
              f"{sl.get('time_sec','N/A'):>12}")

        if rouge:
            print(f"\nROUGE分数（多Agent相对于单次LLM）:")
            for k, v in rouge.items():
                print(f"  {k}: P={v['p']:.4f}  R={v['r']:.4f}  F1={v['f']:.4f}")

        print(f"\n结论: {sm.get('verdict','')}")
        print(f"{'='*60}")

    def print_user_scores(self, results: dict):
        """打印用户评分结果"""
        print(f"\n{'='*60}")
        print("用户主观评分结果")
        print(f"{'='*60}")
        print(f"评估人数: {results.get('evaluator_count', 1)}")
        print(f"综合平均分: {results.get('overall_average', 0)}/5.0  "
              f"({results.get('overall_average',0)/5*100:.0f}分/百分制)")
        print(f"\n各维度评分:")
        for dim, data in results.get("by_dimension", {}).items():
            bar = "█" * int(data["mean"]) + "░" * (5 - int(data["mean"]))
            print(f"  {dim:<10} {bar} {data['mean']:.2f}/5.0")
        print(f"{'='*60}")

    def save_json(self, data: dict, filename: str = "eval_results.json"):
        """保存评估结果到JSON文件（可导入Excel制图）"""
        import os
        os.makedirs("eval_output", exist_ok=True)
        path = os.path.join("eval_output", filename)
        with open(path, "w", encoding="utf-8") as f:
            # 移除content字段（太长）
            clean = {k: v for k, v in data.items() if k != "content"}
            json.dump(clean, f, ensure_ascii=False, indent=2)
        print(f"\n评估结果已保存: {path}")
        return path

