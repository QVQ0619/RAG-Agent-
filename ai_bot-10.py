# ai_bot-10.py
import os
import asyncio
from typing import Optional, Generator
from qwen_agent.agents import Assistant
from qwen_agent.tools.base import BaseTool, register_tool
import warnings
import gradio as gr
import time
import base64
from dotenv import load_dotenv

warnings.filterwarnings("ignore")

# 加载 .env 文件中的环境变量
load_dotenv()

# 从环境变量获取 API Key（如果未配置，则使用默认值用于测试）
TAVILY_API_KEY = os.getenv('TAVILY_API_KEY', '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')

# 注册自定义 Tavily 搜索工具（在模块级别定义，确保工具能被正确注册）
@register_tool('tavily_search')
class TavilySearchTool(BaseTool):
    description = '互联网搜索工具，用于获取最新的信息、新闻、价格、数据等。当用户问题涉及以下内容时必须使用此工具：1)时效性信息（最新事件、价格、数据）2)本地知识库没有的信息 3)与保险无关的通用知识（如黄金价格、天气、科技等）'
    parameters = [{
        'name': 'query',
        'type': 'string',
        'description': 'The search query',
        'required': True
    }]

    def call(self, params, **kwargs):
        from tavily import TavilyClient
        
        query = params.get('query', '')
        print(f"\n[TOOL] Tavily 搜索被调用：{query}")
        client = TavilyClient(api_key=TAVILY_API_KEY)
        
        try:
            response = client.search(query, search_depth="advanced")  # 使用 advanced 深度获取更多信息
            print(f"[TOOL] 搜索结果数量：{len(response.get('results', []))}")
            results = []
            for result in response.get('results', []):
                results.append(f"Title: {result.get('title', '')}\nContent: {result.get('content', '')}\nURL: {result.get('url', '')}")
            return "\n\n".join(results) if results else "No results found."
        except Exception as e:
            print(f"[TOOL] 搜索失败：{str(e)}")
            return f"Search failed: {str(e)}"

def init_agent_service():
    """初始化具备 Elasticsearch RAG 和网络搜索能力的助手服务"""
    
    # ... (省略与 ai_bot-9.py 相同的代码) ...
    # 步骤 1: LLM 配置
    llm_cfg = {
        'model': 'qwen-max',
        'model_server': 'dashscope',
        'api_key': os.getenv('DASHSCOPE_API_KEY'),
        'generate_cfg': {
            'top_p': 0.8
        }
    }

    # 步骤 2: RAG 配置
    rag_cfg = {
        "rag_backend": "elasticsearch",
        "es": {
            "host": "https://localhost",
            "port": 9200,
            "user": "elastic",
            "password": os.getenv('ELASTICSEARCH_PASSWORD', 'xXsXEus5L3dyQU6QW7m4'),
            "index_name": "my_insurance_docs_index"
        },
        "parser_page_size": 500
    }

    # 步骤 3: 系统指令和工具
    system_instruction = '''你是一个 AI 助手，具备本地知识库检索和互联网搜索能力。

请遵循以下原则回答用户问题：

1. **相关性判断优先**：首先分析用户问题是否与保险、金融产品相关
   - 如果问题明显与保险无关（如：黄金价格、天气、新闻、科技等），直接使用 tavily_search 工具从互联网搜索
   - 如果问题与保险相关，先使用检索工具从本地知识库查找

2. **本地知识库检索**：
   - 仔细评估检索结果是否与用户问题真正相关
   - 如果检索结果不相关或相关性很低，立即使用 tavily_search 工具搜索

3. **互联网搜索**：在以下情况必须使用 tavily_search：
   - 问题涉及当前事件、新闻、价格、数据等时效性信息
   - 本地知识库没有相关信息
   - 检索到的信息与问题不匹配

4. **综合回答**：结合检索到的信息，给出专业、准确的回答。

记住：不要强行回答本地知识库中没有答案的问题，善用搜索工具！'''

    # 配置工具列表 - 使用已注册的 Tavily 搜索工具
    tools_cfg = []
    if TAVILY_API_KEY and not TAVILY_API_KEY.startswith('tvly-dev-'):
        tools_cfg = ['tavily_search']  # 使用模块级别注册的工具
    else:
        print("⚠️  警告：未配置有效的 Tavily API Key，已禁用联网搜索功能")
        print("   请在 .env 文件中设置 TAVILY_API_KEY 环境变量")


    # 获取文件夹下所有文件
    file_dir = os.path.join(os.path.dirname(__file__), 'docs')
    files = []
    if os.path.exists(file_dir):
        for file in os.listdir(file_dir):
            file_path = os.path.join(file_dir, file)
            if os.path.isfile(file_path):
                files.append(file_path)
    print('知识库文件列表:', files)

    # 步骤 4: 创建智能体实例
    bot = Assistant(
        llm=llm_cfg,
        system_message=system_instruction,
        function_list=tools_cfg,
        files=files,
        rag_cfg=rag_cfg
    )
    return bot

# 全局变量
bot = init_agent_service()
session_histories = {}

def get_session_id():
    return str(time.time())

def stream_predict(history: list, session_id: str) -> Generator:
    # 从 chatbot history 中获取最新的用户问题
    if not history or len(history) == 0:
        print("\n[DEBUG] 错误：history 为空！")
        yield history
        return
    
    # 获取最后一个用户问题（history[-1][0]）
    query = history[-1][0]
    print(f"\n[DEBUG] 从 history 中提取用户问题：{query}")
    
    if session_id not in session_histories:
        session_histories[session_id] = []
    
    messages = session_histories[session_id]
    messages.append({'role': 'user', 'content': query})
    
    print(f"[DEBUG] 当前消息历史：{len(messages)} 条")
    
    history[-1][1] = ""
    full_response = ""

    for response in bot.run(messages=messages):
        print(f"[DEBUG] LLM 响应内容：{response[-1]['content'][:200] if response and response[-1]['content'] else 'None'}...")
        if response and response[-1]['role'] == 'assistant':
            new_text = response[-1]['content']
            if new_text != full_response:
                delta = new_text[len(full_response):]
                history[-1][1] += delta
                full_response = new_text
                yield history

    messages.append({'role': 'assistant', 'content': full_response})
    session_histories[session_id] = messages
    print(f"[DEBUG] 最终回复长度：{len(full_response)}")


def get_image_base64(image_path):
    """将图片文件转换为 Base64 编码的字符串"""
    try:
        with open(image_path, "rb") as img_file:
            return base64.b64encode(img_file.read()).decode('utf-8')
    except Exception as e:
        print(f"Error reading image file: {e}")
        return ""
        
def load_css(css_path):
    """读取 CSS 文件内容"""
    try:
        with open(css_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        print(f"Error reading css file: {e}")
        return ""

def main():
    """启动自定义的 Gradio Web 图形界面"""

    current_dir = os.path.dirname(os.path.abspath(__file__))
    static_dir_path = os.path.join(current_dir, "static")
    
    # --- Base64 嵌入图片 ---
    logo_path = os.path.join(static_dir_path, "logo.png")
    logo_base64 = get_image_base64(logo_path)
    logo_data_uri = f"data:image/png;base64,{logo_base64}"

    # --- 读取并内联 CSS ---
    css_content = load_css(os.path.join(static_dir_path, "styles.css"))
    # 为 Logo 添加大小限制
    css_content += "\n#logo-img { width: 40px !important; height: 40px !important; }"

    
    with gr.Blocks(css=css_content, theme=gr.themes.Soft(primary_hue="blue", secondary_hue="purple")) as demo:
        session_id = gr.State(get_session_id)
        
        with gr.Row():
            with gr.Column(scale=2, elem_id="sidebar"):
                with gr.Row(elem_id="logo"):
                    # 使用 Base64 Data URI 直接嵌入 Logo
                    gr.HTML(f'<img id="logo-img" src="{logo_data_uri}" alt="logo">')
                    gr.HTML('<h1 id="logo-text">知乎直答</h1>')
                
                gr.Button("🔍  搜索", elem_classes=["sidebar-btn", "active"])
                knowledge_btn = gr.Button("📚  知识库", elem_classes="sidebar-btn")
                favorites_btn = gr.Button("⭐  收藏", elem_classes="sidebar-btn")
                history_btn = gr.Button("🕒  历史", elem_classes="sidebar-btn")
            
            with gr.Column(scale=8, elem_id="main-chat"):
                # ... (省略与 ai_bot-9.py 相同的布局代码) ...
                with gr.Row(elem_id="chat-header"):
                    gr.HTML('<h1 id="chat-header-title">用提问发现世界</h1><p id="chat-header-subtitle">输入你的问题，或使用「@快捷引用」对知乎答主、知识库进行提问</p>')

                chatbot = gr.Chatbot(elem_id="chatbot", bubble_full_width=False, height=550)
                
                with gr.Row(elem_id="suggestion-row") as suggestion_row:
                    suggestions = ['介绍下雇主责任险', '雇主责任险和工伤保险有什么主要区别？', '最近有什么新的保险产品推荐吗？']
                    suggestion_btns = []
                    for s in suggestions:
                        btn = gr.Button(s, elem_classes="suggestion-btn")
                        suggestion_btns.append(btn)
                
                with gr.Row(elem_id="input-container-wrapper"):
                    with gr.Row(elem_id="input-container"):
                        textbox = gr.Textbox(container=False, show_label=False, placeholder="输入你的问题...", scale=10)
                        submit_btn = gr.Button("↑", scale=1, min_width=0, variant="primary")
        
        # 事件处理函数
        def on_submit(query, history):
            print(f"\n[Gradio Event] on_submit 被调用，query: '{query}'")
            if not query or not query.strip():
                print("[Gradio Event] 警告：query 为空！")
                return gr.update(value="", visible=True), history
            history.append([query, None])
            return gr.update(value="", visible=True), history

        def on_suggestion_click(suggestion, history):
            print(f"\n[Gradio Event] 建议按钮被点击：'{suggestion}'")
            history.append([suggestion, None])
            return gr.update(value="", visible=False), history, gr.update(visible=False)
        
        def show_not_implemented_toast():
            gr.Info("功能暂未实现，敬请期待！")

        knowledge_btn.click(show_not_implemented_toast, None, None)
        favorites_btn.click(show_not_implemented_toast, None, None)
        history_btn.click(show_not_implemented_toast, None, None)

        submit_event = textbox.submit(on_submit, [textbox, chatbot], [textbox, chatbot], queue=False)
        submit_event.then(lambda: gr.update(visible=False), None, suggestion_row)
        submit_event.then(stream_predict, [chatbot, session_id], chatbot)

        click_event = submit_btn.click(on_submit, [textbox, chatbot], [textbox, chatbot], queue=False)
        click_event.then(lambda: gr.update(visible=False), None, suggestion_row)
        click_event.then(stream_predict, [chatbot, session_id], chatbot)
        
        for btn in suggestion_btns:
            s_click_event = btn.click(on_suggestion_click, [btn, chatbot], [textbox, chatbot, suggestion_row], queue=False)
            s_click_event.then(stream_predict, [chatbot, session_id], chatbot)


    print("正在启动 AI 助手 Web 界面 (v10)...")
    demo.launch()

if __name__ == '__main__':
    main()
