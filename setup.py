'''
Created on Mar 24, 2012

@author: tin@byg.dtu.dk

Run from command line:

python setup.py sdist
python setup.py bdist_wininst

This will generate a distribution zip file and a windows executable installer
Can be installed by running from the unzipped temporary directory:

python setup.py install

Or from development directory, in development mode - will reflect changes made
in the original development directory instantly automatically.

python setup.py develop
'''

from setuptools import setup, find_packages

if __name__ == "__main__":
    setup(
        zip_safe=False,
        name="pydatastorage",
        version="0.75",
        description="Package for storing georelated timeseries in HDF5 files.",
        author="Thomas Ingeman-Nielsen",
        author_email="tin@byg.dtu.dk",
        url="http://???/",
        keywords=["hdf5", "Timeseries", "Timelapse"],
        classifiers=[
            "Programming Language :: Python",
            "Programming Language :: Python :: 2.7",
            "Development Status :: 3 - Alpha",
            "Operating System :: Microsoft :: Windows",
            "License :: OSI Approved :: GNU General Public License (GPL)",
            "Intended Audience :: Science/Research",
            "Topic :: Software Development :: Libraries :: Python Modules",
            "Topic :: Scientific/Engineering", ],
        packages=find_packages(),
        include_package_data=True,
        package_data={
            # If any package contains *.txt files, include them:
            '': ['*.xml', '*.txt', '*.FOR', '*.for', '*.pyf', '*.pyd']},
        long_description="""\
pydatastorage
----------------
Package for storing georelated timeseries in HDF5 files. It includes definitions
for TimeSeries, TimeLapse measurements as well as a special ERTTimeLapse dataset
for storing electrical resistivity tomography datasets.
The package is intended for automatic parsing and storing of datafiles that are
regularly uploaded to a server. A standard parser class is defined, which can be
subclassed to implement handling of specific datatypes.

Besides ERT datasets, the datastorage container is intended for holding any kind
of climate related data series, e.g. air or soil temperatures, precipitation,
etc. but can also accommodate more complex measurements like dual needle heat
pulse measurements, Active Layer depth probing and other geo-related field
observations.

""")
