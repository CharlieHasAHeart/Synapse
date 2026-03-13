import os
from dashscope import MultiModalConversation

from scenedetect import open_video, SceneManager
from scenedetect.detectors import ContentDetector
from scenedetect.scene_manager import save_images

class VisionProcessor:
    """
    负责处理视频关键帧提取和视觉分析任务 (使用PySceneDetect和本地文件)。
    """
    def __init__(self, oss_handler):
        self.oss_handler = oss_handler
        print("Vision Processor 初始化成功。")

    def extract_keyframes(self, video_path: str, output_dir: str) -> list[str]:
        """使用PySceneDetect检测场景切换，并提取每个场景的第一帧作为关键帧。"""
        print(f"正在使用 PySceneDetect 从 '{video_path}' 提取场景关键帧...")
        video = open_video(video_path)
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=27.0))
        scene_manager.detect_scenes(video, show_progress=True)
        scene_list = scene_manager.get_scene_list()
        
        if not scene_list:
            print("警告：未检测到任何场景切换。")
            return []

        save_images(
            scene_list=scene_list,
            video=video,
            num_images=1,
            output_dir=output_dir,
            image_name_template='$SCENE_NUMBER'
        )

        extracted_files = sorted([
            os.path.join(output_dir, f)
            for f in os.listdir(output_dir) if f.endswith('.png')
        ])
        
        print(f"成功提取 {len(extracted_files)} 帧场景关键帧到目录: {output_dir}")
        return extracted_files

    def batch_analyze_keyframes(self, image_paths: list[str]) -> str:
        """批量分析一组本地图片路径，并返回一个整合的描述文本。"""
        if not image_paths:
            return "没有提供任何图片进行分析。"
        
        print(f"正在批量分析 {len(image_paths)} 张本地图片...")

        messages = [{'role': 'user', 'content': []}]
        for local_path in image_paths:
            messages[0]['content'].append({'image': local_path})
        
        prompt = (
            "你是一位教学助理。请按顺序为以上每一张图片生成一个简洁、精确的一句话描述。"
            "重点关注图片中的标题、图表、代码或关键术语。"
            "将所有描述整理成一个带编号的列表返回。"
        )
        messages[0]['content'].append({'text': prompt})

        try:
            response = MultiModalConversation.call(
                model='qwen-vl-max-latest',
                messages=messages
            )

            if response.status_code == 200:
                print("视觉批量分析成功！✅")
                
                # --- 修复点：解析API返回的列表，提取文本内容 ---
                raw_content = response.output.choices[0].message.content
                
                if isinstance(raw_content, list) and raw_content:
                    text_content = ""
                    for item in raw_content:
                        if isinstance(item, dict) and 'text' in item:
                            text_content = item['text']
                            break
                    return text_content
                else:
                    return str(raw_content)
            else:
                error_message = (
                    f"视觉分析API请求失败，状态码: {response.status_code}\n"
                    f"错误代码: {response.code}\n错误信息: {response.message}"
                )
                print(error_message)
                return error_message

        except Exception as e:
            print(f"视觉分析过程中发生异常: {e}")
            raise