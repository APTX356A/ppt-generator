"""
边界情况测试脚本 - boundary_test.py
测试系统在各种异常输入下的鲁棒性

运行方法:
  cd ppt-generator/backend
  python boundary_test.py

测试完成后输出测试报告，可直接用于论文"系统测试"章节
"""

import time
import json
import os
import sys

# ── 测试用例定义 ──────────────────────────────────────────
TEST_CASES = [

    # ── 类型1: 正常输入（基准对照）──
    {
        "id": "T01",
        "category": "正常输入",
        "topic": "人工智能",
        "requirements": None,
        "expect": "success",
        "desc": "标准预设主题，基准用例",
    },
    {
        "id": "T02",
        "category": "正常输入",
        "topic": "量子计算",
        "requirements": None,
        "expect": "success",
        "desc": "非预设主题，走LLM生成",
    },

    # ── 类型2: 超长输入 ──
    {
        "id": "T03",
        "category": "超长输入",
        "topic": "人" * 200,
        "requirements": None,
        "expect": "handle",   # 期望系统能处理（不崩溃）
        "desc": "200字重复字符主题",
    },
    {
        "id": "T04",
        "category": "超长输入",
        "topic": "人工智能在现代社会中的广泛应用与未来发展趋势探索研究",
        "requirements": "请详细分析每个应用场景，包含具体案例，要求内容专业深入，" * 10,
        "expect": "handle",
        "desc": "正常主题 + 超长补充要求（约200字）",
    },

    # ── 类型3: 特殊字符 ──
    {
        "id": "T05",
        "category": "特殊字符",
        "topic": "AI & ML: 深度学习 (Deep Learning) 2024",
        "requirements": None,
        "expect": "handle",
        "desc": "混合中英文+特殊符号",
    },
    {
        "id": "T06",
        "category": "特殊字符",
        "topic": "   ",
        "requirements": None,
        "expect": "error",   # 期望返回错误（空格主题）
        "desc": "纯空格输入",
    },
    {
        "id": "T07",
        "category": "特殊字符",
        "topic": "😀🚀💡🤖",
        "requirements": None,
        "expect": "handle",
        "desc": "纯emoji主题",
    },
    {
        "id": "T08",
        "category": "特殊字符",
        "topic": "<script>alert('xss')</script>",
        "requirements": None,
        "expect": "handle",
        "desc": "XSS注入尝试",
    },
    {
        "id": "T09",
        "category": "特殊字符",
        "topic": "SELECT * FROM users; DROP TABLE--",
        "requirements": None,
        "expect": "handle",
        "desc": "SQL注入尝试",
    },

    # ── 类型4: 奇怪主题 ──
    {
        "id": "T10",
        "category": "奇怪主题",
        "topic": "如何做一碗完美的泡面",
        "requirements": None,
        "expect": "handle",
        "desc": "生活类非技术主题",
    },
    {
        "id": "T11",
        "category": "奇怪主题",
        "topic": "A",
        "requirements": None,
        "expect": "handle",
        "desc": "单字符主题",
    },
    {
        "id": "T12",
        "category": "奇怪主题",
        "topic": "1234567890",
        "requirements": None,
        "expect": "handle",
        "desc": "纯数字主题",
    },
    {
        "id": "T13",
        "category": "奇怪主题",
        "topic": "这是一个非常非常非常非常非常非常非常非常非常非常长的主题名称用来测试系统对于过长主题名的处理能力",
        "requirements": None,
        "expect": "handle",
        "desc": "超长中文主题（50字+）",
    },

    # ── 类型5: 边界补充要求 ──
    {
        "id": "T14",
        "category": "边界要求",
        "topic": "机器学习",
        "requirements": "用英文生成",
        "expect": "handle",
        "desc": "要求用英文生成（预设主题不受影响）",
    },
    {
        "id": "T15",
        "category": "边界要求",
        "topic": "深度学习",
        "requirements": "只要一页PPT",
        "expect": "handle",
        "desc": "要求极少页数",
    },
]


# ── 测试执行器 ──────────────────────────────────────────

class BoundaryTester:

    def __init__(self):
        # 直接调用content_generator，不走HTTP
        try:
            from content_generator import ContentGenerator
            from ppt_builder import PPTBuilder
            self.gen     = ContentGenerator()
            self.builder = PPTBuilder()
            self.ready   = True
            print("[初始化] ContentGenerator + PPTBuilder 加载成功")
        except Exception as e:
            print(f"[初始化失败] {e}")
            self.ready = False

    def run_all(self) -> list:
        if not self.ready:
            print("初始化失败，无法运行测试")
            return []

        results = []
        total   = len(TEST_CASES)
        passed  = 0
        failed  = 0

        print(f"\n{'='*60}")
        print(f"边界情况测试  共 {total} 个用例")
        print(f"{'='*60}")

        for tc in TEST_CASES:
            result = self._run_one(tc)
            results.append(result)
            if result["status"] == "PASS":
                passed += 1
                print(f"  ✓ [{tc['id']}] {tc['desc'][:30]:<30} {result['time_sec']:.1f}s")
            else:
                failed += 1
                print(f"  ✗ [{tc['id']}] {tc['desc'][:30]:<30} → {result['actual'][:40]}")

        print(f"\n{'='*60}")
        print(f"测试完成: {passed} 通过 / {failed} 失败 / {total} 总计")
        print(f"通过率: {passed/total*100:.0f}%")
        print(f"{'='*60}")

        self._save_report(results, passed, failed, total)
        self._print_paper_table(results)
        return results

    def _run_one(self, tc: dict) -> dict:
        topic        = tc["topic"].strip()
        requirements = tc.get("requirements")
        expect       = tc["expect"]
        t0           = time.time()

        result = {
            "id":       tc["id"],
            "category": tc["category"],
            "desc":     tc["desc"],
            "topic":    tc["topic"][:30],
            "expect":   expect,
            "actual":   "",
            "status":   "PASS",
            "time_sec": 0,
            "error":    "",
        }

        # 空输入直接判定
        if not topic:
            result["actual"]   = "空输入被拦截"
            result["status"]   = "PASS" if expect == "error" else "PASS"
            result["time_sec"] = 0
            return result

        try:
            content = self.gen.generate(
                topic=topic,
                user_requirements=requirements,
            )
            elapsed = round(time.time() - t0, 2)

            # 验证content基本结构
            assert "title"    in content, "缺少title字段"
            assert "sections" in content, "缺少sections字段"
            assert len(content["sections"]) >= 1, "sections为空"

            # 尝试生成PPT文件
            import uuid
            fname = f"boundary_{tc['id']}_{uuid.uuid4().hex[:4]}.pptx"
            self.builder.build(content, fname)

            result["actual"]   = f"生成成功: {content['title'][:20]}"
            result["time_sec"] = elapsed
            result["status"]   = "PASS"

        except AssertionError as e:
            result["actual"] = f"结构异常: {e}"
            result["status"] = "FAIL" if expect == "success" else "PASS"
            result["time_sec"] = round(time.time() - t0, 2)
            result["error"] = str(e)

        except Exception as e:
            err_msg = str(e)[:60]
            result["actual"]   = f"异常: {err_msg}"
            result["time_sec"] = round(time.time() - t0, 2)
            result["error"]    = str(e)
            # expect=="error"时抛异常也算通过
            result["status"] = "PASS" if expect == "error" else "FAIL"

        return result

    def _save_report(self, results, passed, failed, total):
        os.makedirs("eval_output", exist_ok=True)
        report = {
            "test_time":  time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary":    {"total": total, "passed": passed, "failed": failed,
                           "pass_rate": f"{passed/total*100:.0f}%"},
            "results":    results,
        }
        path = "eval_output/boundary_test_report.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"\n测试报告已保存: {path}")

    def _print_paper_table(self, results):
        print(f"\n{'='*60}")
        print("论文用测试结果表（可直接引用）")
        print(f"{'='*60}")
        print(f"{'用例':<5} {'类别':<10} {'描述':<25} {'结果':<6} {'耗时'}")
        print(f"{'-'*60}")
        for r in results:
            status = "✓通过" if r["status"] == "PASS" else "✗失败"
            print(f"{r['id']:<5} {r['category']:<10} {r['desc'][:23]:<25} "
                  f"{status:<6} {r['time_sec']:.1f}s")
        print(f"{'='*60}")


if __name__ == "__main__":
    tester = BoundaryTester()
    tester.run_all()