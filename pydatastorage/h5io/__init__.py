from .datastore import DataStore
from .timeseries import TimeSeriesDataSet
from .timelapse import TimeLapseDataSet
from .ert_timelapse import ERTTimeLapseDataSet

from .bases import DataSetRegistry

# This dictionary is used for chosing what type of dataset to handle.
# It should be adapted to allow extension by plugin functionality.
# See:
# http://lkubuntu.wordpress.com/2012/10/02/writing-a-python-plugin-api/
# http://stackoverflow.com/questions/932069/building-a-minimal-plugin-architecture-in-python

dataset_dict = {
    'TimeSeries':   TimeSeriesDataSet,
    'TimeLapse':    TimeLapseDataSet,
    'ERTTimeLapse': ERTTimeLapseDataSet
    }