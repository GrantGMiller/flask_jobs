from os import path

from setuptools import setup

this_directory = path.abspath(path.dirname(__file__))
with open(path.join(this_directory, 'README.rst'), encoding='utf-8') as f:
    long_description = f.read()

packages = ['flask_jobs']

setup(
    name="flask_jobs",
    version="1.0.19", # fix JobScheduler.Find method
    # version="1.0.18", # fix import error
    # version="1.0.16", # added JobScheduler.Find method
    # version="1.0.15", # added thread safety
    packages=packages,
    install_requires=[
        "flask-dictabase",
        'python-crontab'
    ],
    author="Grant miller",
    author_email="grant@grant-miller.com",
    description="An easy job scheduling interface for flask projects.",
    long_description=long_description,
    long_description_content_type="text/x-rst",
    license="PSF",
    keywords="grant miller flask job scheduler",
    url="https://github.com/GrantGMiller/flask_jobs",  # project home page, if any
    project_urls={
        "Source Code": "https://github.com/GrantGMiller/flask_jobs",
    },
)
