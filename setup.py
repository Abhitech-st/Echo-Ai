from setuptools import setup, find_packages

setup(
    name="echo-companion",
    version="0.1.0",
    packages=find_packages(),
    install_requires=open("requirements.txt").read().splitlines(),
    entry_points={"console_scripts": ["echo=run:main"]},
    python_requires=">=3.10",
    description="An autonomous AI companion that learns workflows",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
)