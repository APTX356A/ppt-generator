"""
一键评估脚本 - run_eval.py
运行方法: python run_eval.py

会依次执行：
  1. 多组主题的结构质量评估
  2. 多Agent vs 单次LLM 对比实验
  3. 用户主观评分收集（交互式）
  4. 输出论文用数据表格 + JSON文件
"""

import json
import os
import time
from evaluator import (
    RougeScorer, BleuScorer, StructureEvaluator,
    ComparisonEvaluator, UserEvaluator, EvalReporter
)

# ── 实验配置 ──────────────────────────────────────────────
# 用于对比实验的主题列表（选择非预设主题，强制走LLM生成）
EVAL_TOPICS = [
    "量子计算",
    "碳中和与绿色能源",
    "元宇宙技术架构",
]

# 是否收集用户评分（True=交互式输入，False=跳过）
COLLECT_USER_SCORES = True

# 用户评估人数
N_EVALUATORS = 1   # 自己测试先填1，正式实验可以请同学帮忙填写


def run_structure_eval():
    """
    第一阶段：批量结构质量评估
    对多个主题生成PPT并打分
    """
    print("\n" + "="*60)
    print("第一阶段：结构质量批量评估")
    print("="*60)

    evaluator = StructureEvaluator()
    reporter  = EvalReporter()
    results   = []

    for topic in EVAL_TOPICS:
        print(f"\n正在评估: {topic}")
        try:
            # 用多Agent生成内容
            from agent_workflow import AgentWorkflow
            from ppt_builder import PPTBuilder
            import uuid
            wf = AgentWorkflow().run(topic)
            if wf["success"]:
                content = wf["content"]
                score   = evaluator.evaluate(content)
                # 同时生成PPT文件
                filename = f"{topic}_{uuid.uuid4().hex[:6]}.pptx"
                PPTBuilder().build(content, filename)
                print(f"  结构分: {score['total']}/100  等级: {score['grade']}  "
                      f"ReviewAgent: {wf['report'].get('final_score',0)}/10  "
                      f"→ output/{filename}")
                results.append({
                    "topic":         topic,
                    "structure":     score,
                    "review_score":  wf["report"].get("final_score", 0),
                    "time_sec":      wf["report"].get("total_time", 0),
                    "pptx_file":     filename,
                })
        except Exception as e:
            print(f"  失败: {e}")
            results.append({"topic": topic, "error": str(e)})

    # 打印汇总表
    print(f"\n{'─'*55}")
    print(f"{'主题':<15} {'结构分':>8} {'等级':>6} {'Review分':>8} {'耗时(s)':>8}")
    print(f"{'─'*55}")
    valid = [r for r in results if "structure" in r]
    for r in valid:
        print(f"{r['topic']:<15} "
              f"{r['structure']['total']:>7}/100 "
              f"{r['structure']['grade']:>6} "
              f"{r['review_score']:>7}/10 "
              f"{r['time_sec']:>7.1f}s")
    if valid:
        avg_struct = sum(r['structure']['total'] for r in valid) / len(valid)
        avg_review = sum(r['review_score'] for r in valid) / len(valid)
        print(f"{'─'*55}")
        print(f"{'平均':<15} {avg_struct:>7.1f}/100 {'':>6} {avg_review:>7.1f}/10")

    return results


def run_comparison_eval():
    """
    第二阶段：多Agent vs 单次LLM 对比实验
    """
    print("\n" + "="*60)
    print("第二阶段：多Agent vs 单次LLM 对比实验")
    print("="*60)

    evaluator = ComparisonEvaluator()
    reporter  = EvalReporter()
    all_results = []

    # 选第一个主题做对比（避免等待太久）
    topic = EVAL_TOPICS[0]
    print(f"\n对比主题: {topic}（同一主题，两种方法各生成一次）")

    result = evaluator.run_comparison(topic)
    reporter.print_comparison_table(result)
    all_results.append(result)

    return all_results


def run_user_eval(topics_done: list):
    """
    第三阶段：用户主观评分（交互式）
    """
    print("\n" + "="*60)
    print("第三阶段：用户主观评分问卷")
    print("="*60)

    # ── 提示去output目录看PPT ──
    print("\n⚠️  阶段1、2已自动生成PPT，请先查看后再打分：")
    print("\n生成的PPT文件在:")
    import glob
    pptx_files = sorted(glob.glob("output/*.pptx"), key=os.path.getmtime, reverse=True)
    shown = pptx_files[:len(EVAL_TOPICS)] if pptx_files else []
    if shown:
        for f in shown:
            print(f"  📄 {os.path.abspath(f)}")
    else:
        print(f"  📁 {os.path.abspath('output')} 目录下的 .pptx 文件")
    print("\n请用WPS或PowerPoint打开以上文件查看效果")
    input("\n看完PPT后按回车键开始评分...")

    ue       = UserEvaluator()
    reporter = EvalReporter()

    # 对多Agent方法评分
    print("\n请对【多Agent工作流】生成的PPT评分：")
    multi_scores = ue.collect_batch(
        n_evaluators=N_EVALUATORS,
        topic=EVAL_TOPICS[0],
        method="多Agent工作流"
    )
    reporter.print_user_scores(multi_scores)

    return {"multi_agent": multi_scores}


def save_all_results(structure_results, comparison_results, user_results=None):
    """保存所有评估结果"""
    reporter = EvalReporter()
    os.makedirs("eval_output", exist_ok=True)

    # 汇总报告
    summary = {
        "eval_time":    time.strftime("%Y-%m-%d %H:%M:%S"),
        "eval_topics":  EVAL_TOPICS,
        "structure_eval": [
            {k: v for k, v in r.items() if k != "content"}
            for r in structure_results
        ],
        "comparison_eval": [
            {k: v for k, v in r.items()
             if k not in ("content", "multi_agent", "single_llm")}
            for r in comparison_results
        ],
    }
    if user_results:
        summary["user_eval"] = {
            k: {kk: vv for kk, vv in v.items() if kk != "raw_scores"}
            for k, v in user_results.items()
        }

    path = reporter.save_json(summary, "eval_summary.json")

    # 打印论文数据摘要
    print("\n" + "="*60)
    print("论文数据摘要（可直接引用）")
    print("="*60)

    valid = [r for r in structure_results if "structure" in r]
    if valid:
        avg = sum(r["structure"]["total"] for r in valid) / len(valid)
        print(f"• 平均结构质量评分: {avg:.1f}/100")

    if comparison_results:
        sm = comparison_results[0].get("summary", {})
        print(f"• 多Agent vs 单次LLM 结构分差距: "
              f"+{sm.get('structure_improvement', 0)}分")
        print(f"• 时间开销: +{sm.get('time_overhead_sec', 0)}秒")
        rouge = comparison_results[0].get("rouge_comparison", {})
        if rouge:
            print(f"• ROUGE-1 F1: {rouge.get('rouge1',{}).get('f',0):.4f}")
            print(f"• ROUGE-2 F1: {rouge.get('rouge2',{}).get('f',0):.4f}")
        bleu = comparison_results[0].get("bleu_comparison", {})
        if bleu:
            print(f"• BLEU-1: {bleu.get('bleu1',0):.4f}")
            print(f"• BLEU-2: {bleu.get('bleu2',0):.4f}")
            print(f"• BLEU-4: {bleu.get('bleu4',0):.4f}")

    if user_results:
        ma = user_results.get("multi_agent", {})
        print(f"• 用户主观评分（多Agent）: "
              f"{ma.get('overall_average',0)}/5.0  "
              f"({ma.get('overall_average',0)/5*100:.0f}分/百分制)")

    print(f"\n完整数据已保存至: {path}")
    print("="*60)


# ── 主程序 ────────────────────────────────────────────────

if __name__ == "__main__":
    print("PPT生成系统评估实验")
    print("华北电力大学 · 毕业设计")
    print("="*60)

    # 阶段1: 结构质量评估
    structure_results = run_structure_eval()

    # 阶段2: 对比实验
    comparison_results = run_comparison_eval()

    # 阶段3: 用户评分（可选）
    user_results = None
    if COLLECT_USER_SCORES:
        user_results = run_user_eval(EVAL_TOPICS)

    # 保存并打印论文数据摘要
    save_all_results(structure_results, comparison_results, user_results)

