# In: Synapse/src/core/graph_nodes.py

import os
from .graph_state import GraphState
from .audio_processor import AudioProcessor
from .vision_processor import VisionProcessor
from .report_generator import ReportGenerator
from .pdf_converter import PDFConverter
from .oss_handler import OSSHandler

# --- 1. 导入我们的新缓存工具 ---
from src.utils.caching import calculate_file_hash, save_to_cache, load_from_cache

class GraphNodes:
    """
    封装了所有LangGraph工作流节点的类。
    (已集成旁路缓存模式)
    """
    def __init__(self):
        self.oss_handler = OSSHandler()
        self.audio_processor = AudioProcessor(self.oss_handler)
        self.vision_processor = VisionProcessor(self.oss_handler)
        self.report_generator = ReportGenerator()
        style_path = os.path.join("src", "configs", "pdf_style.css")
        self.pdf_converter = PDFConverter(style_path=style_path)
        print("Graph Nodes 初始化成功，所有处理器已准备就绪。")
        
        self.base_output_dir = "output_data"
        os.makedirs(os.path.join(self.base_output_dir, "audio"), exist_ok=True)
        os.makedirs(os.path.join(self.base_output_dir, "keyframes"), exist_ok=True)
        os.makedirs(os.path.join(self.base_output_dir, "reports"), exist_ok=True)
    
    # --- 2. 新增一个辅助方法来获取视频哈希 ---
    def _get_video_hash(self, state: GraphState) -> str:
        """从状态中计算并返回视频文件的哈希值。"""
        video_path = state['video_path']
        # 为了避免重复计算，可以将哈希值也存入状态，但这里为了简化，每次都计算
        return calculate_file_hash(video_path)

    def process_audio(self, state: GraphState) -> dict:
        """音频处理节点：提取、上传、转写 (带缓存)。"""
        print("--- 节点: 音频处理 ---")
        node_name = "audio_processing"
        video_hash = self._get_video_hash(state)
        
        # --- 旁路缓存：读取 ---
        cached_data = load_from_cache(video_hash, node_name)
        if cached_data:
            return cached_data

        try:
            video_path = state['video_path']
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            
            output_audio_path = os.path.join(self.base_output_dir, "audio", f"{base_name}.mp3")
            self.audio_processor.extract_audio(video_path, output_audio_path)
            
            audio_object_name = f"audio/{os.path.basename(output_audio_path)}"
            self.oss_handler.upload_file(output_audio_path, audio_object_name)
            
            audio_url = self.oss_handler.get_signed_url(audio_object_name)
            transcript = self.audio_processor.transcribe_audio_from_oss(audio_url)
            
            if not transcript:
                raise ValueError("音频转写失败，未返回有效文字稿。")
            
            # --- 旁路缓存：写入 ---
            output_data = {"audio_path": output_audio_path, "transcript": transcript}
            save_to_cache(video_hash, node_name, output_data)
            
            return output_data
        except Exception as e:
            print(f"音频处理节点发生错误: {e}")
            return {"error_log": f"Audio processing failed: {e}"}

    def process_vision(self, state: GraphState) -> dict:
        """视觉处理节点：提取关键帧并进行分析 (带缓存)。"""
        print("--- 节点: 视觉处理 ---")
        node_name = "vision_processing"
        video_hash = self._get_video_hash(state)
        
        # --- 旁路缓存：读取 ---
        cached_data = load_from_cache(video_hash, node_name)
        if cached_data:
            return cached_data

        try:
            video_path = state['video_path']
            output_keyframes_dir = os.path.join(self.base_output_dir, "keyframes")
            
            keyframe_paths = self.vision_processor.extract_keyframes(video_path, output_keyframes_dir)
            visual_descriptions = self.vision_processor.batch_analyze_keyframes(keyframe_paths)
            
            # --- 旁路缓存：写入 ---
            output_data = {"keyframe_paths": keyframe_paths, "visual_descriptions": visual_descriptions}
            save_to_cache(video_hash, node_name, output_data)

            return output_data
        except Exception as e:
            print(f"视觉处理节点发生错误: {e}")
            return {"error_log": f"Vision processing failed: {e}"}

    def generate_report(self, state: GraphState) -> dict:
        """报告生成节点：调用LLM生成Markdown报告 (带缓存)。"""
        print("--- 节点: 报告生成 ---")
        # 注意：这里的缓存逻辑稍有不同，因为它依赖于重试。
        # 我们只缓存第一次成功生成的结果。
        node_name = "report_generation"
        video_hash = self._get_video_hash(state)
        
        attempts = state.get('generation_attempts', 0)
        refinement_prompt = state.get('refinement_prompt')

        # 如果是第一次尝试，且没有优化指令，则尝试读取缓存
        if attempts == 0 and not refinement_prompt:
            cached_data = load_from_cache(video_hash, node_name)
            if cached_data:
                # 缓存命中时，也要增加一次尝试次数
                cached_data_with_attempts = {**cached_data, "generation_attempts": 1}
                return cached_data_with_attempts
        
        current_attempts = attempts + 1
        
        transcript = state.get('transcript', "无音频内容。")
        visual_descriptions = state.get('visual_descriptions', "无视觉内容。")
        
        try:
            markdown_report = self.report_generator.generate_report(transcript, visual_descriptions, refinement_prompt)
            
            # 只有在第一次成功生成时才写入缓存，避免将优化后的报告覆盖初始报告
            if attempts == 0 and not refinement_prompt:
                save_to_cache(video_hash, node_name, {"markdown_report": markdown_report})

            return {"markdown_report": markdown_report, "generation_attempts": current_attempts}
        except Exception as e:
            print(f"报告生成节点发生错误: {e}")
            return {"error_log": f"Report generation failed: {e}"}

    def convert_to_pdf(self, state: GraphState) -> dict:
        """PDF转换节点：将Markdown报告转换为PDF (通常很快，无需缓存)。"""
        print("--- 节点: PDF转换 ---")
        try:
            markdown_report = state['markdown_report']
            video_path = state['video_path']
            base_name = os.path.splitext(os.path.basename(video_path))[0]
            
            output_pdf_path = os.path.join(self.base_output_dir, "reports", f"{base_name}_report.pdf")
            report_title = f"'{base_name}' 视频分析报告"
            
            self.pdf_converter.markdown_to_pdf(markdown_report, output_pdf_path, report_title)
            return {"final_pdf_path": output_pdf_path}
        except Exception as e:
            print(f"PDF转换节点发生错误: {e}")
            return {"error_log": f"PDF conversion failed: {e}"}