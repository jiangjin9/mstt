import os
from setuptools import setup, find_packages

setup(
    name='graph_analyzer',
    version='1.0.0',
    packages=find_packages(),
    install_requires=[
    ],
    entry_points={
        'console_scripts': [
            'graph_analyzer=graph_analyzer.main:main',  # Allows running `graph_analyzer`
        ],
    },
    author='Ascend Team',
    description='Graph Analyzer used for graph analysis and dump data analysis',
    long_description=open('README.md', encoding='utf-8').read() if os.path.exists('README.md') else '',
    long_description_content_type='text/markdown',
    url='https://gitee.com/ascend/mstt/tree/master/debug/accuracy_tools/graph_analyzer/graph_analyzer',
    classifiers=[
        'Programming Language :: Python :: 3',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
    ],
    python_requires='>=3.6',
)
