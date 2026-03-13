# In: Synapse/src/core/graph_router.py

from .graph_state import GraphState
from dashscope import Generation
import json # 确保导入json库

class GraphRouter:
    """
    包含了所有用于LangGraph条件分支的路由逻辑函数。
    (已植入调试探针)
    """
    def __init__(self):
        print("Graph Router 初始化成功。")
        self.quality_check_model = 'qwen-turbo' 

    def route_after_data_processing(self, state: GraphState) -> str:
        """
        在聚合节点之后进行路由，此时所有并行分支都已完成。
        """
        print("--- 路由器: 数据处理后 ---")
        
        if state.get('error_log'):
            print(f"决策: 在数据处理阶段检测到错误。-> 走向失败处理")
            return "handle_failure"
        
        transcript_exists = bool(state.get('transcript'))
        vision_desc_exists = bool(state.get('visual_descriptions'))

        if transcript_exists and vision_desc_exists:
            print("决策: 音频和视觉处理均成功。-> 走向报告生成")
            return "generate_report"
        else:
            error_msg = "聚合节点后数据不完整: "
            if not transcript_exists: error_msg += "缺少音频文字稿. "
            if not vision_desc_exists: error_msg += "缺少视觉描述. "
            state['error_log'] = error_msg
            print(f"决策: {error_msg} -> 走向失败处理")
            return "handle_failure"

    def route_after_report_generation(self, state: GraphState) -> str:
        """
        在报告初步生成后进行路由，决定是最终确定还是循环优化。
        """
        print("--- 路由器: 报告生成后 (质量检查) ---")
        
        if state.get('error_log') and "Report generation failed" in state.get('error_log', ''):
             print(f"决策: 报告生成节点内部发生错误。-> 走向失败处理")
             return "handle_failure"

        generation_attempts = state.get('generation_attempts', 0)
        if generation_attempts >= 2:
            print(f"决策: 已达到最大重试次数 ({generation_attempts}次)。-> 强制走向PDF转换")
            return "finalize_report"

        markdown_report = state.get('markdown_report')
        if not markdown_report:
            print("决策: 未生成报告内容。-> 走向失败处理")
            state['error_log'] = "Report generation node did not produce a markdown report."
            return "handle_failure"

        # 质检逻辑
        try:
            prompt = f"""
            以下是一份AI生成的视频学习报告。请判断这份报告是否内容详实、结构完整。
            如果报告质量合格，请只回答 "yes"。
            如果报告内容过于简略、空洞或缺少关键信息，请只回答 "no"。

            报告内容：
            ---
            {markdown_report[:1000]}... 
            ---
            """
            response = Generation.call(
                model=self.quality_check_model,
                prompt=prompt,
                stream=False
            )
            
            decision = response.output.text.strip().lower()
            print(f"质检模型返回决策: '{decision}'")

            if "yes" in decision:
                print("决策: 报告质量合格。-> 走向PDF转换")
                return "finalize_report"
            else:
                print("决策: 报告质量不合格。-> 循环，优化报告")
                return "refine_report"

        except Exception as e:
            print(f"质检过程中发生错误: {e} -> 默认质量合格，继续流程")
            return "finalize_report"