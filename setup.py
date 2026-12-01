from setuptools import find_namespace_packages, setup


with open('requirements.txt') as f:
    requirements = f.read().splitlines()


setup(
    name='aoco',
    version='1.2.0',
    description='Advent of Code runner cli application',
    author='Tomer Groisman',
    packages=find_namespace_packages(include=["aoco", "aoco.*"], exclude=["*.__pycache__"]),
    package_data={"aoco": ["blueprint/*.py", "blueprint/.gitignore"]},
    python_requires=">=3.12",
    install_requires=requirements,
    entry_points={
        'console_scripts': [
            'aoco = aoco.__main__:main',
        ],
    },
    include_package_data=True
)
