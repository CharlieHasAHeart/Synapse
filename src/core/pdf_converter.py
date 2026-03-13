import markdown2
from playwright.sync_api import sync_playwright
import os

class PDFConverter:
    def __init__(self, style_path: str = None):
        self.style_path = style_path
        self.style_content = ""
        if self.style_path and os.path.exists(self.style_path):
            with open(self.style_path, 'r', encoding='utf-8') as f:
                self.style_content = f.read()
        print("PDF Converter 初始化成功。")

    def markdown_to_pdf(self, markdown_content: str, output_pdf_path: str, report_title: str = "Synapse 视频分析报告"):
        """
        将Markdown字符串内容转换为带页眉页脚的精美PDF文件。
        """
        print(f"正在将Markdown内容转换为PDF，保存至: {output_pdf_path}")
        
        # 1. 将Markdown转换为HTML
        html_body = markdown2.markdown(markdown_content, extras=["fenced-code-blocks", "tables"])

        # 2. 嵌入CSS样式，构建完整的HTML文档
        full_html = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8"><title>{report_title}</title><style>{self.style_content}</style></head>
        <body>{html_body}</body></html>
        """

        # --- 3. 定义专业的页眉和页脚模板 ---
        # 这是一个HTML片段，可以使用内联CSS进行样式设计
        # Playwright会自动替换特殊的class:
        # 'date' -> 打印日期
        # 'title' -> 文档标题
        # 'url' -> 文档URL
        # 'pageNumber' -> 当前页码
        # 'totalPages' -> 总页数
        header_template = f"""
        <div style="width: 100%; font-size: 9px; padding: 0 40px; color: #666; display: flex; justify-content: space-between;">
            <span>{report_title}</span>
            <span><span class="date"></span></span>
        </div>
        """

        footer_template = """
        <div style="width: 100%; font-size: 9px; padding: 0 40px; color: #666; display: flex; justify-content: center;">
            <span>第 <span class="pageNumber"></span> / <span class="totalPages"></span> 页</span>
        </div>
        """

        # 4. 使用Playwright将HTML渲染并打印为PDF
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page()
                page.set_content(full_html)
                page.pdf(
                    path=output_pdf_path,
                    format='A4',
                    print_background=True,
                    # --- 启用并应用页眉页脚 ---
                    display_header_footer=True,
                    header_template=header_template,
                    footer_template=footer_template,
                    # --- 设置页边距，为页眉页脚留出空间 ---
                    margin={
                        "top": "60px",
                        "bottom": "60px",
                        "left": "40px",
                        "right": "40px"
                    }
                )
                browser.close()
            print(f"✅ PDF报告成功生成！")
        except Exception as e:
            print(f"❌ 生成PDF时发生错误: {e}")
            raise