from DataFile import H5DataFile
from TimeSeriesGroup import H5TimeSeriesGroup
from TimeLapseGroup import H5TimeLapseGroup
from ERTTimeLapseGroup import H5ERTTimeLapseGroup



# This dictionary is used for chosing what type of dataset to handle.
# It should be adapted to allow extension by plugin functionality.
# See:
# http://lkubuntu.wordpress.com/2012/10/02/writing-a-python-plugin-api/
# http://stackoverflow.com/questions/932069/building-a-minimal-plugin-architecture-in-python

dataset_dict = {
    'TimeSeries':   H5TimeSeriesGroup,
    'TimeLapse':    H5TimeLapseGroup,
    'ERTTimeLapse': H5ERTTimeLapseGroup
    }