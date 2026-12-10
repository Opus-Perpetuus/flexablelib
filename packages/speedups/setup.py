import os
import re

from setuptools import Extension, setup

HERE = os.path.dirname(os.path.abspath(__file__))


def version():
    with open(os.path.join(HERE, 'flexablelib_speedups', '__init__.py')) as f:
        return re.search(r"__version__ = '([^']+)'", f.read()).group(1)


def readme():
    with open(os.path.join(HERE, 'README.md'), encoding='utf-8') as f:
        return f.read()


setup(
    name='flexablelib-speedups',
    version=version(),
    description='Optional C acceleration of terminal frame drawing for '
                'flexablelib (cut, pad, borders, frame diffs, images).',
    long_description=readme(),
    long_description_content_type='text/markdown',
    author='Benjamin Ramirez',
    author_email='chilerito12@gmail.com',
    url='https://github.com/Opus-Perpetuus/flexablelib',
    license='MIT',
    project_urls={
        'Documentation': 'https://github.com/Opus-Perpetuus/flexablelib/wiki',
        'Source': 'https://github.com/Opus-Perpetuus/flexablelib',
        'Issues': 'https://github.com/Opus-Perpetuus/flexablelib/issues',
        'Discussions': 'https://github.com/Opus-Perpetuus/flexablelib/discussions',
        'Changelog': 'https://github.com/Opus-Perpetuus/flexablelib/blob/main/CHANGELOG.md',
        'Releases': 'https://github.com/Opus-Perpetuus/flexablelib/releases',
    },
    keywords=['terminal', 'tui', 'c-extension', 'performance', 'speedups', 'rendering', 'unicode-width', 'flexablelib'],
    packages=['flexablelib_speedups'],
    ext_modules=[Extension('flexablelib_speedups._frames',
                           sources=['flexablelib_speedups/_frames.c'],
                           depends=['flexablelib_speedups/_width_tables.h',
                                    'flexablelib_speedups/_ascii_table.h'],
                           # No compiler: the install still succeeds and
                           # flexablelib keeps its pure-Python frame code.
                           optional=True),
                 Extension('flexablelib_speedups._images',
                           sources=['flexablelib_speedups/_images.c'],
                           optional=True)],
    python_requires='>=3.8',
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Environment :: Console',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: C',
        'Programming Language :: Python :: 3',
        'Intended Audience :: Developers',
        'Programming Language :: Python :: 3 :: Only',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: Python :: 3.14',
        'Operating System :: OS Independent',
        'Topic :: Software Development :: Libraries',
        'Topic :: Terminals',
    ],
)
