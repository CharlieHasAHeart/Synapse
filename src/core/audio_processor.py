import os
import ffmpeg
import dashscope
from dashscope.audio.asr import Transcription # 1. 确保使用的是正确的 Transcription 类
import time
import requests
import json

class AudioProcessor:
    """
    负责处理音频提取和语音转写任务 (根据Fun-ASR官方文档重构)。
    """
    def __init__(self, oss_handler):
        self.oss_handler = oss_handler
        print("Audio Processor 初始化成功。")

    def extract_audio(self, video_path: str, output_audio_path: str) -> str:
        """从视频文件中提取音频并保存为MP3，固定采样率为16000Hz。"""
        print(f"正在从 '{video_path}' 提取音频...")
        try:
            (
                ffmpeg
                .input(video_path)
                .output(output_audio_path, acodec='mp3', ar=16000, ac=1)
                .overwrite_output()
                .run(quiet=True)
            )
            print(f"音频成功提取并保存至: {output_audio_path}")
            return output_audio_path
        except ffmpeg.Error as e:
            print(f"FFmpeg 提取音频失败: {e.stderr.decode('utf8')}")
            raise

    def _download_and_parse_result(self, transcription_url: str) -> str:
        """从给定的URL下载转写结果JSON文件，并解析成纯文本。"""
        try:
            print(f"正在从 {transcription_url} 下载最终结果...")
            response = requests.get(transcription_url)
            response.raise_for_status()
            
            result_data = response.json()
            
            full_transcript = ""
            if "transcripts" in result_data and len(result_data["transcripts"]) > 0:
                sentences = result_data["transcripts"][0].get("sentences", [])
                full_transcript = " ".join([s['text'] for s in sentences])
            
            return full_transcript
        
        except requests.RequestException as e:
            print(f"下载转写结果失败: {e}")
            return None
        except json.JSONDecodeError:
            print(f"解析最终结果JSON失败。")
            return None

    def transcribe_audio_from_oss(self, oss_url: str) -> str:
        """提交一个异步语音转写任务，等待结果，并下载/解析最终文字稿。"""
        print("正在提交异步语音转写任务 (使用Transcription类)...")
        
        try:
            # 2. 确保使用的是 Transcription.async_call
            task_response = Transcription.async_call(
                model='fun-asr-mtl',
                file_urls=[oss_url]
            )
            task_id = task_response.output.task_id
            
            if not task_id:
                print("错误：未能从API响应中获取task_id。")
                print(f"完整响应: {task_response}")
                return None

            print(f"任务提交成功，Task ID: {task_id}")

            # 3. 确保使用的是 Transcription.fetch
            while True:
                print("正在查询任务状态...")
                query_response = Transcription.fetch(task=task_id)
                status = query_response.output.task_status
                
                if status == 'SUCCEEDED':
                    print("转写任务成功！✅")
                    results = query_response.output.get('results')
                    if results and len(results) > 0 and results[0]['subtask_status'] == 'SUCCEEDED':
                        transcription_url = results[0].get('transcription_url')
                        return self._download_and_parse_result(transcription_url)
                    else:
                        print(f"任务成功但未找到有效的结果URL。详情: {results}")
                        return None
                elif status == 'FAILED':
                    print("转写任务失败。❌")
                    print(f"失败详情: {query_response}")
                    return None
                else:
                    print(f"任务仍在进行中 (状态: {status})，10秒后重试...")
                    time.sleep(10)
        except Exception as e:
            print(f"语音转写过程中发生异常: {e}")
            raise