from typing import TypedDict, List, Optional

class GraphState(TypedDict):
    """
    定义了在整个LangGraph工作流中传递的状态。

    Attributes:
        video_path: 初始输入的视频本地路径。
        audio_path: 提取出的音频文件的本地路径。
        transcript: 音频转写的完整文字稿。
        keyframe_paths: 提取出的关键帧的本地路径列表。
        visual_descriptions: 对关键帧的批量分析描述。
        markdown_report: 初步生成的Markdown格式报告。
        final_pdf_path: 最终生成的PDF报告的本地路径。
        
        # --- 用于控制流程和错误处理的字段 ---
        error_log: 记录流程中遇到的错误信息。
        generation_attempts: 报告生成的重试次数。
        refinement_prompt: 用于指导报告优化的额外指令。
    """
    video_path: str
    audio_path: Optional[str] = None
    transcript: Optional[str] = None
    keyframe_paths: Optional[List[str]] = None
    visual_descriptions: Optional[str] = None
    markdown_report: Optional[str] = None
    final_pdf_path: Optional[str] = None
    
    error_log: Optional[str] = None
    generation_attempts: int = 0
    refinement_prompt: Optional[str] = None