import os
import sys
import shutil
from dotenv import load_dotenv
import dashscope

# LangGraph imports
from langgraph.graph import StateGraph, END, START

# 导入我们自己的核心模块
from src.core.graph_state import GraphState
from src.core.graph_nodes import GraphNodes
from src.core.graph_router import GraphRouter
from src.utils.caching import calculate_file_hash
from src.core.oss_handler import OSSHandler

def setup_environment():
    """加载 .env 文件中的环境变量并设置 DashScope API 密钥。"""
    load_dotenv()
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        print("错误：未在 .env 文件中找到 DASHSCOPE_API_KEY。")
        sys.exit(1)
    dashscope.api_key = api_key
    print("✅ 环境配置加载成功。")

def cleanup_previous_run(output_dir: str, oss_handler: OSSHandler):
    """清理上一次运行的本地和云端产出物，以确保全新运行。"""
    print("-" * 50)
    print("🧹 开始清理上一次的运行产出物...")
    
    audio_dir = os.path.join(output_dir, "audio")
    keyframes_dir = os.path.join(output_dir, "keyframes")
    
    if os.path.exists(audio_dir):
        shutil.rmtree(audio_dir)
        print(f"  - 已删除本地目录: {audio_dir}")
    if os.path.exists(keyframes_dir):
        shutil.rmtree(keyframes_dir)
        print(f"  - 已删除本地目录: {keyframes_dir}")

    oss_handler.cleanup_bucket(prefix='audio/')
    
    print("🧹 清理完成。")
    print("-" * 50)

def main():
    """主执行函数，定义并运行带有缓存和清理功能的LangGraph工作流。"""
    print("🚀 Synapse LangGraph 项目启动...")

    try:
        # 0. 初始化
        setup_environment()
        nodes = GraphNodes()
        router = GraphRouter()
        
        # 可选：在每次运行前清理，以进行全新测试
        # cleanup_previous_run("output_data", nodes.oss_handler)

        # 1. 定义图
        workflow = StateGraph(GraphState)

        # 2. 添加节点
        workflow.add_node("process_audio", nodes.process_audio)
        workflow.add_node("process_vision", nodes.process_vision)
        def aggregate_results_node(state: GraphState):
            print("--- 节点: 聚合数据 ---")
            return {}
        workflow.add_node("aggregate_results", aggregate_results_node)
        workflow.add_node("generate_report", nodes.generate_report)
        workflow.add_node("convert_to_pdf", nodes.convert_to_pdf)
        def handle_failure_node(state: GraphState):
            print("--- 节点: 处理失败 ---")
            error_message = state.get('error_log', '未知错误')
            print(f"错误详情: {error_message}")
            return {}
        workflow.add_node("handle_failure", handle_failure_node)
        def set_refinement_prompt_node(state: GraphState):
            print("--- 节点: 设置优化指令 ---")
            return {"refinement_prompt": "报告内容过于简略，请对每个知识点进行更深入的解释，并增加实例。"}
        workflow.add_node("refine_report", set_refinement_prompt_node)

        # 3. 定义图的结构
        workflow.add_edge(START, "process_audio")
        workflow.add_edge(START, "process_vision")
        workflow.add_edge("process_audio", "aggregate_results")
        workflow.add_edge("process_vision", "aggregate_results")
        workflow.add_conditional_edges("aggregate_results", router.route_after_data_processing, {"generate_report": "generate_report", "handle_failure": "handle_failure"})
        workflow.add_conditional_edges("generate_report", router.route_after_report_generation, {"finalize_report": "convert_to_pdf", "refine_report": "refine_report", "handle_failure": "handle_failure"})
        workflow.add_edge("refine_report", "generate_report")
        workflow.add_edge("convert_to_pdf", END)
        workflow.add_edge("handle_failure", END)

        # 4. 编译图
        app = workflow.compile()
        
        # 5. 执行工作流
        print("🚀 开始执行LangGraph工作流...")
        video_file_name = "地球脉动第一季第01集.mp4"
        input_video_path = os.path.join("input_data", video_file_name)
        
        initial_state = {"video_path": input_video_path}

        final_state_data = None
        for s in app.stream(initial_state, stream_mode="values"):
            print(f"\n--- 节点 '{list(s.keys())[0]}' 执行完毕 ---")
            final_state_data = s

        print("-" * 50)
        if final_state_data and final_state_data.get("final_pdf_path"):
            print(f"🎉🎉🎉 Synapse LangGraph 项目全流程执行完毕！🎉🎉🎉")
            print(f"最终PDF报告已生成: {final_state_data['final_pdf_path']}")
        else:
            print("工作流执行完毕，但未能生成最终PDF报告。请检查上面的日志获取详情。")
            
    except Exception as e:
        print(f"\n❌ 在主流程中发生严重错误: {e}")
        sys.exit(1)
        
if __name__ == "__main__":
    main()