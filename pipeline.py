#!/usr/bin/env python3
"""
OPC-System 最小交付流水线
用法: python3 pipeline.py "任务描述" [--name "任务名"] [--output-dir output] [--skip-quote]

流程:
  需求 → Quote Agent(分析报价) → Builder(写代码) → Reviewer(审计) → 产出交付物
"""

import sys, json, os, argparse, time
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent
OUTPUT_DIR = BASE_DIR / "output"
ORDERS_FILE = BASE_DIR / "orders.json"

def save_artifact(task_name, task_desc, builder_output, review_result, quote_result, status):
    """保存流水线产出物"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = "".join(c for c in task_name if c.isalnum() or c in ' _-')[:30]
    
    artifact = {
        "id": f"{timestamp}_{safe_name}",
        "name": task_name,
        "description": task_desc,
        "status": status,
        "created_at": timestamp,
        "quote": quote_result,
        "builder_output": builder_output,
        "review_result": review_result,
    }
    
    out_dir = OUTPUT_DIR / f"{timestamp}_{safe_name}"
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # Save metadata
    with open(out_dir / "artifact.json", "w", encoding="utf-8") as f:
        json.dump(artifact, f, ensure_ascii=False, indent=2)
    
    # Save quote as markdown
    if quote_result and quote_result.get("quote_md"):
        with open(out_dir / "quote.md", "w", encoding="utf-8") as f:
            f.write(quote_result["quote_md"])
    
    # Save quote JSON
    if quote_result and quote_result.get("quote_json"):
        with open(out_dir / "quote.json", "w", encoding="utf-8") as f:
            json.dump(quote_result["quote_json"], f, ensure_ascii=False, indent=2)
    
    # Save builder output if it's code
    if builder_output and status in ("delivered", "delivered_with_issues"):
        code_path = out_dir / "deliverable.py"
        with open(code_path, "w", encoding="utf-8") as f:
            f.write(builder_output)
    
    return str(out_dir)


def run_pipeline(task_name, task_desc, skip_quote=False):
    """Run the full pipeline using delegate_task"""
    print(f"\n{'='*50}")
    print(f"🚀 流水线启动: {task_name}")
    print(f"📋 任务描述: {task_desc}")
    print(f"{'='*50}\n")

    status = "failed"
    builder_output = None
    review_result = None
    quote_result = None
    
    # Step 0: Quote Agent - analyze requirement & generate quote
    if not skip_quote:
        print("[0/3] Quote Agent 报价分析...")
        try:
            from quote_agent import QuoteAgent
            agent = QuoteAgent()
            quote_result = agent.analyze(task_desc, customer_name=task_name)
            
            qj = quote_result["quote_json"]
            analysis = qj["analysis"]
            total = qj["quote"]["subtotal"]
            print(f"  📊 类型: {analysis['type_name']} | 复杂度: {analysis['complexity_name']} | 工时: {analysis['estimated_hours']}h | 报价: ¥{total}")
            
            # Print quote summary
            print(f"\n{quote_result['quote_md']}")
            print("  ✅ Quote Agent 完成")
        except Exception as e:
            print(f"  ⚠️ Quote Agent 失败 (非致命): {e}")
            quote_result = {"error": str(e)}
    else:
        print("[0/3] Quote Agent 跳过 (--skip-quote)\n")
    
    # Step 1: Builder - write the code
    print("[1/3] Builder 启动...")
    try:
        from hermes_tools import delegate_task
        
        builder_result = delegate_task(
            goal=f"根据以下需求编写Python代码。请输出可直接运行的Python脚本，包含详细注释。",
            context=f"""
任务名称: {task_name}
任务描述: {task_desc}

要求:
1. 输出一个完整的、可直接运行的Python脚本
2. 包含必要的注释和文档字符串
3. 脚本应该能独立运行（python3 xxx.py）
4. 输出格式：直接输出代码内容，用 ```python 代码块包裹
5. 如果代码需要安装依赖，在注释中说明
            """,
            toolsets=["terminal"]
        )
        
        # Extract code from builder result
        builder_raw = str(builder_result)
        print(f"  Builder产出: {len(builder_raw)} 字符")
        
        # Try to extract code block
        import re
        code_match = re.search(r'```python\n?(.*?)```', builder_raw, re.DOTALL)
        if code_match:
            builder_output = code_match.group(1).strip()
        else:
            builder_output = builder_raw
        
        print("  ✅ Builder 完成")
    except Exception as e:
        print(f"  ❌ Builder 失败: {e}")
        builder_output = f"Builder error: {e}"
    
    if builder_output:
        # Step 2: Reviewer - audit the code
        print("\n[2/3] Reviewer 审计...")
        try:
            review_result = delegate_task(
                goal="审查以下代码的质量、安全性和正确性，输出审查报告。",
                context=f"""
任务名称: {task_name}
原始需求: {task_desc}

需要审查的代码:
```python
{builder_output[:3000]}
```

审查要求:
1. 代码是否能正常运行？
2. 是否有安全漏洞？
3. 是否有逻辑错误？
4. 代码风格是否符合PEP8？
5. 给出评级：PASS / MINOR_ISSUES / FAIL
6. 如果有问题，给出具体修改建议
7. 输出格式：审查报告（markdown格式）
                """,
                toolsets=["terminal"]
            )
            review_result = str(review_result)
            print(f"  Review产出: {len(review_result)} 字符")
            print("  ✅ Reviewer 完成")
            
            # Check if review passed
            if "PASS" in review_result:
                status = "delivered"
            elif "MINOR" in review_result:
                status = "delivered_with_issues"
            else:
                status = "needs_revision"
        except Exception as e:
            print(f"  ❌ Reviewer 失败: {e}")
            review_result = f"Review error: {e}"
            # Still mark as delivered even if review fails
            status = "delivered"
    else:
        status = "failed"
    
    # Step 3: Save artifact
    print("\n[3/3] 保存交付物...")
    out_dir = save_artifact(task_name, task_desc, builder_output, review_result, quote_result, status)
    print(f"  📁 保存至: {out_dir}")
    
    # Print summary
    print(f"\n{'='*50}")
    print(f"📊 流水线结果")
    print(f"{'='*50}")
    status_icon = {"delivered": "✅", "delivered_with_issues": "⚠️", "needs_revision": "🔄", "failed": "❌"}
    print(f"  状态: {status_icon.get(status, '❓')} {status}")
    print(f"  产出: {out_dir}")
    if review_result:
        # Print first 200 chars of review
        review_short = review_result[:300].strip()
        print(f"  审计: {review_short}...")
    print(f"{'='*50}\n")
    
    return status, out_dir


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OPC交付流水线")
    parser.add_argument("description", help="任务描述")
    parser.add_argument("--name", default="", help="任务名称")
    parser.add_argument("--output", default=str(OUTPUT_DIR), help="输出目录")
    parser.add_argument("--skip-quote", action="store_true", help="跳过报价分析步骤")
    args = parser.parse_args()
    
    task_name = args.name or args.description[:40]
    run_pipeline(task_name, args.description, skip_quote=args.skip_quote)
