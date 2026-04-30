from setuptools import setup, find_packages

setup(
    name="openclaw-agent-ping",
    version="0.1.0",
    description="Health check CLI for Agentic AI infrastructure (OpenClaw Agent Toolkit Day 001)",
    author="Wilson Hoe",
    author_email="hello@wilsonhoe.com",
    url="https://github.com/wilsonhoe/openclaw-agent-ping",
    license="MIT",
    py_modules=["agent_ping"],
    install_requires=[
        "requests>=2.28.0",
        "psutil>=5.9.0",
    ],
    entry_points={
        "console_scripts": [
            "agent-ping=agent_ping:main",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Topic :: System :: Monitoring",
    ],
)