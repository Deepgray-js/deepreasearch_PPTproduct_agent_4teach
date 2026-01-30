# 多智能体协作任务：深度研究与PPT制作

本项目演示了如何使用 LangChain (V1/LCEL) 和 DashScope (通义千问) 搭建一个多智能体协作流程。

## 智能体说明

1.  **ResearchAgent (研究智能体)**: 负责针对给定主题进行深度研究，并生成详细的 Markdown 报告。
2.  **PPTAgent (PPT智能体)**: 负责将研究报告转化为 PPT 的大纲结构，并使用 `python-pptx` 库生成物理文件。

## 环境搭建

1.  **创建虚拟环境**:
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```

2.  **安装依赖**:
    ```bash
    pip install langchain langchain-community dashscope python-pptx python-dotenv
    ```

3.  **配置 API 密钥**:
    在 `.env` 文件中填写你的 DashScope API 密钥：
    ```
    DASHSCOPE_API_KEY=your_api_key_here
    ```

## 运行方式

直接运行 `main.py` 并按照提示输入主题：
```bash
python main.py
```

## 文件结构

-   `main.py`: 主程序，负责编排智能体协作逻辑。
-   `agents.py`: 智能体类定义（ResearchAgent, PPTAgent）。
-   `utils.py`: 通用工具（LLM 初始化）。
-   `.env`: 环境变量配置。
