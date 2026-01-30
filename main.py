import argparse
import sys
from agents import IntentClarifier, Orchestrator, WorkerAgent, ReviewerAgent, PPTAgent

def main():
    print("=== 深度研究与PPT生成 (Orchestrator-Workers 架构) ===")
    
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    # 1. 意图确认逻辑
    clarifier = IntentClarifier()
    current_topic = ""
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", type=str, default=None)
    args = parser.parse_args()
    
    if args.topic:
        current_topic = args.topic
    else:
        current_topic = input("\n请输入您的研究需求: ").strip()

    while True:
        print(f"[*] 正在分析需求意图...")
        check = clarifier.run(current_topic)
        if check.is_clear:
            print("[+] 意图清晰，准备开始研究。")
            break
        else:
            print(f"\n[!] 需求不够清晰: {check.clarification_needed}")
            additional_info = input("请补充更多信息 (或输入 'quit' 退出): ").strip()
            if additional_info.lower() == 'quit':
                sys.exit(0)
            current_topic += f" (补充信息: {additional_info})"

    # 2. 任务规划
    orchestrator = Orchestrator()
    print(f"\n[*] 正在规划研究方案...")
    plan = orchestrator.plan(current_topic)
    print(f"[+] 规划完成，共拆分为 {len(plan.sub_tasks)} 个子任务。")
    print(f"    理由: {plan.reasoning}")

    # 3. 执行研究循环
    reviewer = ReviewerAgent()
    final_report = ""
    iteration = 0
    max_iterations = 3

    while iteration < max_iterations:
        iteration += 1
        print(f"\n--- 正在进行第 {iteration} 轮研究与评估 ---")
        
        all_results = []
        for i, sub_task in enumerate(plan.sub_tasks):
            worker = WorkerAgent(task_name=f"子任务-{i+1}")
            result = worker.run(sub_task)
            all_results.append(result)
        
        print("[*] 正在整合研究成果...")
        report = orchestrator.synthesize("\n".join(all_results))
        
        print("[*] 正在评估报告质量...")
        review = reviewer.run(report)
        
        if review.is_high_quality:
            print("[+] 报告质量达标！")
            final_report = report
            break
        else:
            print(f"[-] 报告未通过评审。反馈: {review.feedback}")
            if iteration < max_iterations:
                print("[*] 准备进行下一轮优化...")
                current_topic += f" (优化建议: {review.feedback})"
            else:
                print("[!] 已达到最大迭代次数，使用当前版本。")
                final_report = report

    # 4. 展示报告
    print("\n" + "="*50)
    print("最终研究报告 (预览)")
    print("="*50)
    print(final_report[:1000] + "..." if len(final_report) > 1000 else final_report)
    print("="*50)

    # 5. PPT 生成确认
    confirm = input("\n是否根据此报告生成 PPT? (y/n): ").strip().lower()
    if confirm == 'y':
        ppt_maker = PPTAgent()
        output_file = ppt_maker.run(final_report)
        if output_file:
            print(f"\n[+] PPT 已成功生成: {output_file}")
        else:
            print("\n[!] PPT 生成失败。")
    else:
        print("\n已跳过 PPT 生成。任务结束。")

if __name__ == "__main__":
    main()
