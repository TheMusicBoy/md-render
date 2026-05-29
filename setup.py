from setuptools import find_packages, setup

setup(
    name='markdown-renderer',
    version='0.1.0',
    description='Extensible markdown processing SDK with custom block support',
    author='TheMusicBoy',
    packages=find_packages(where='sdk'),
    package_dir={'': 'sdk'},
    python_requires='>=3.8',
    install_requires=['pyyaml'],
    entry_points={
        'console_scripts': [
            'mr-launcher=markdown_renderer.cli:main',
        ],
    },
)
