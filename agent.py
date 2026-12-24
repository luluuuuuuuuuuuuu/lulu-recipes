from schemas import RecipeResult
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain_tavily import TavilySearch
from langgraph.checkpoint.memory import InMemorySaver
from prompts import recipe_prompt

# 加载环境变量
load_dotenv()

# 初始化模型
qwen = ChatOpenAI(
    model="qwen3.8-omni-flash",
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
    use_responses_api=False,
    extra_body={"enable_thinking": False}
)

# 初始化搜索工具
search_tool = TavilySearch(
    max_results=3
)

# 创建食谱 Agent
def build_recipe_agent():
    memory = InMemorySaver()

    return create_agent(
        model=qwen,
        system_prompt=recipe_prompt,
        tools=[search_tool],
        checkpointer=memory
    )

# 创建结构化输出模型
structured_qwen = qwen.with_structured_output(
    RecipeResult,
    method="function_calling"
)