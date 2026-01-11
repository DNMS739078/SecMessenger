from setuptools import setup, find_packages

with open('requirements.txt', 'r') as f:
    requirements = f.readlines()

setup(
    name='s3cMessenger',
    version='1.0.0',
    description='Secure SMTP server for offline/online environments',
    author='Security Team',
    author_email='security@example.com',
    packages=find_packages(),
    install_requires=[req.strip() for req in requirements],
    entry_points={
        'console_scripts': [
            'smtp-server = app.main:main',
        ],
    },
    classifiers=[
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'License :: OSI Approved :: MIT License',
        'Operating System :: OS Independent',
        'Topic :: Communications :: Email :: Mail Transport Agents',
        'Topic :: Security',
    ],
    python_requires='>=3.8',
)