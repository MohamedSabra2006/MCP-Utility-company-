from setuptools import setup, find_packages

setup(
    name="mcp_utility",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "langgraph>=0.2.0",
        "langchain-core>=0.3.0",
        "langchain-openai>=0.1.0",
        "fastapi>=0.110.0",
        "uvicorn>=0.28.0",
        "pydantic>=2.0.0",
        "aiosqlite>=0.20.0",
    ],
    python_requires=">=3.10",
)