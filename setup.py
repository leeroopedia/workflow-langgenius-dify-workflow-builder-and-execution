"""Package setup for dify-workflow SDK."""

from pathlib import Path

from setuptools import find_packages, setup

long_description = Path("README.md").read_text(encoding="utf-8")

setup(
    name="dify-workflow",
    version="0.1.0",
    description="Python SDK for building and executing DAG-based AI workflows on the Dify platform",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Dify Community",
    license="MIT",
    python_requires=">=3.10",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    install_requires=[
        "httpx>=0.27.0,<1.0.0",
        "httpx-sse>=0.4.0,<1.0.0",
        "pydantic>=2.0.0,<3.0.0",
        "pyyaml>=6.0,<7.0",
    ],
    extras_require={
        "dev": [
            "pytest>=8.0",
            "pytest-asyncio>=0.23",
            "ruff>=0.4",
        ],
    },
    entry_points={
        "console_scripts": [
            "dify-workflow=dify_workflow.cli:main",
        ],
    },
)
