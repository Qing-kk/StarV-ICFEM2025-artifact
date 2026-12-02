from setuptools import setup, find_packages

def read_requirements(filename='requirements.txt'):
    with open(filename) as f:
        return [line.strip() for line in f
                if line.strip() and not line.startswith('#')]

setup(
    name="starv", 
    version="0.1",
    packages=find_packages(),
    install_requires=read_requirements(),
    python_requires='>=3.9',
    entry_points={
        'console_scripts': [
            # verify a user-defined linear system from a JSON configuration
            'starv-verify=StarV.verifier.krylov_func.linear_system_verifier:main',
        ],
    },
)