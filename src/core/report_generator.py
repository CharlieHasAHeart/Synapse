from dashscope import Generation

class ReportGenerator:
    """
    负责整合多模态信息并调用大语言模型生成最终报告。
    (已更新以使用标准messages格式调用)
    """
    def __init__(self):
        print("Report Generator 初始化成功。")

    def _build_final_prompt(self, transcript: str, vision_desc: str, refinement_prompt: str = None) -> str:
        """
        构建用于生成最终报告的、结构化的长文本Prompt。
        """
        refinement_section = ""
        if refinement_prompt:
            refinement_section = f"""
            ---
            ### **【重要优化指令】**
            你上一次生成的报告被判断为质量不合格。请严格遵循以下指令对报告进行优化和重写：
            **{refinement_prompt}**
            ---
            """

        prompt = f"""
        你是一位顶级的课程分析专家和学习笔记撰写人。
        你的任务是根据下面提供的【课程语音文字稿】和【课程关键画面描述】，为学生生成一份详尽、深入、结构化的学习报告。

        {refinement_section}

        ---
        ### 【课程语音文字稿】
        {transcript}
        ---
        ### 【课程关键画面描述】
        {vision_desc}
        ---

        请严格遵循以下要求，完成最终的报告撰写：

        1.  **全局视角**: 完整阅读并理解全部语音和画面内容，梳理出课程的整体逻辑和核心脉络。
        2.  **信息融合**: 将语音内容与对应的画面描述进行智能关联。例如，当语音提到某个概念时，请结合当时画面的内容（如图表、代码）来进行解释。
        3.  **深度提炼**: 不要简单地罗列信息。你需要进行归纳、总结和提炼，产出真正有价值的知识点。
        4.  **严格格式化**: 最终报告必须严格遵循以下的Markdown格式，不得有任何偏差。

        ---
        # **课程深度学习报告**

        ## **1. 课程核心摘要 (Executive Summary)**
        *   **课程主题**: [在此处用一句话精准概括课程的核心主题]
        *   **核心目标**: [在此处列出本课程旨在达成的2-3个关键学习目标]
        *   **知识脉络**: [在此处简述课程内容的逻辑递进关系，例如：从概念到实例，再到高级应用]

        ## **2. 关键知识点详解 (Key Concepts in Detail)**
        *   **知识点一**: [标题]
            *   **定义与解释**: [结合语音和画面，详细解释这个知识点的定义、内涵和外延]
            *   **实例佐证**: [从内容中找出支撑该知识点的具体例子、图表或代码截图内容]
        *   **知识点二**: [标题]
            *   **定义与解释**: [同上]
            *   **实例佐证**: [同上]
        *   ... (根据实际内容生成足够多的知识点)

        ## **3. 重要操作与实践步骤 (Actionable Steps & Practices)**
        *   (如果课程包含操作演示，请在此处按顺序列出关键步骤，并结合画面描述进行说明。如果没有，则写“本课程主要为理论讲解，不涉及具体操作步骤。”)
        
        ## **4. 总结与延伸思考 (Conclusion & Further Thinking)**
        *   **核心结论**: [在此处用一段话总结课程最重要的结论和带回家的信息 (Take-home Message)]
        *   **延伸思考**: [基于课程内容，提出1-2个能够激发学生进一步思考的开放性问题]
        ---
        """
        return prompt

    def generate_report(self, transcript: str, vision_desc: str, refinement_prompt: str = None) -> str:
        """
        调用qwen3-max模型，生成最终报告。
        """
        print("正在构建最终Prompt并调用 qwen3-max 模型...")
        
        final_prompt_text = self._build_final_prompt(transcript, vision_desc, refinement_prompt)
        
        messages = [{'role': 'user', 'content': final_prompt_text}]

        try:
            response = Generation.call(
                model='qwen3-max',
                messages=messages,
                stream=False,
                result_format='message'
            )

            if response.status_code == 200:
                print("最终报告生成成功！✅")
                content = response.output.choices[0].message.content
                return content if content else "错误：API成功返回但内容为空。"
            else:
                error_message = (
                    f"报告生成API请求失败，状态码: {response.status_code}\n"
                    f"错误代码: {response.code}\n错误信息: {response.message}"
                )
                print(error_message)
                return error_message
        
        except Exception as e:
            print(f"报告生成过程中发生异常: {e}")
            raise