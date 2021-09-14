from tables import *
import numpy as np
import re
import os.path
import datetime as dt
from matplotlib.dates import num2date, drange

import pdb

from TimeSeriesGroup import BaseSeriesMeasurement, SensorEntity, \
                            ParameterValue, ParameterString, DataFileList
from TimeSeriesGroup import H5TimeSeriesGroup
from TimeSeriesGroup import SensorProperty as SeriesSensorProperty

"""
There are some deficiencies in the Matlab reading of pytables hdf5 files
See discussion and alternative m-file implementations in:

http://osdir.com/ml/python.pytables.user/2006-03/msg00052.html
http://webcache.googleusercontent.com/search?q=cache:http://wiki.scipy.org/Cookbook/hdf5_in_Matlab
https://groups.google.com/forum/#!topic/pydata/_DcLruAqh6k

"""


class Slice(IsDescription):
    SliceID = Int64Col(pos=0, dflt=0)
    TimeStamp = Int64Col(pos=1)
    ParamSetID = Int64Col(pos=2, dflt=-1)


class SliceMeasurement(BaseSeriesMeasurement):
    SensorID = Int32Col(pos=7, dflt=-1)
    SliceID = Int64Col(pos=8, dflt=0)


class SensorProperty(SeriesSensorProperty):
    SliceID = Int64Col(pos=7, dflt=-1)


class H5TimeLapseGroup(H5TimeSeriesGroup):
    type = 'TimeLapse'
    
    #def __init__(self, h5file, group=None, path="", description=""):
    #    """Constructor method for H5TimeLapseGroup class.
    #    
    #    """                 
    #    self.h5file = h5file
    #    self.group = group
    #    self.path = path
    #    self.description = description
    #    
    #    # Check if name exists...
    #    if path:
    #        if path in h5file:
    #            self.group = h5file.getNode(path)
    #        else:
    #            self.create()
    #        
    #    if self.group:
    #        self.path = self.group._v_pathname
    #        self.description = self.group._v_attrs['TITLE']
    #        if self.group._v_attrs['type'] != self.type:
    #            raise TypeError('The group exists but has wrong type! '
    #                            '({0})'.format(self.group._v_attrs['type']))
    #    else:
    #        raise IOError('The group does not exist and could not be created!')
        
    def create(self):
        """Create a group based on the path stored in in self.path, and create
        appropriate tables in that group.
        
        """
        
        if self.path in self.h5file:
            raise ValueError('Group already exists!')
        
        path_to_parent, group_name = os.path.split(self.path)
        
        self.group = self.h5file.createGroup(path_to_parent, group_name, 
                                             self.description)
        self.group._v_attrs.type = self.type
        self.group._v_attrs.SRID = self.SRID
        if self.timeepoch is not None:
            self.group._v_attrs.timeepoch = self.timeepoch.__str__()
        else:
            self.group._v_attrs.timeepoch = "2000-01-01 00:00:00+00:00"
        self.group._v_attrs.timeunit = self.timeunit or 's'
        
        # Create the appropriate tables
        self.h5file.createTable(self.group, 'TimeSlice', Slice,
                                    "Defines time slices of the time lapse series")

        self.h5file.createTable(self.group, 'Measurement', SliceMeasurement,
                                    "Holds actual measurements")
        self.h5file.createTable(self.group, 'SensorEntity', SensorEntity,
                                    "Information about individual sensors")
        self.h5file.createTable(self.group, 'SensorProperty', SensorProperty,
                                    "Properties of individual sensors, e.g. "
                                    "calibration values or contact resistances")
        self.h5file.createTable(self.group, 'ParameterValue', ParameterValue,
                                    "Table of measurement parameter values. "
                                    "Could be information such as excitation "
                                    "time, number of repeats in an average etc.")                                    
        self.h5file.createTable(self.group, 'ParameterString', ParameterString,
                                    "Table of measurement parameter strings."
                                    "Could be information about which file the "
                                    "measurement was loaded from, what "
                                    "measurement configuration was used etc.")
        self.h5file.createTable(self.group, 'DataFileList', DataFileList,
                                    "Holds names of data files that were "
                                    "imported, and a flag to show that import "
                                    "was successful.")

    def get_or_create_slice(self, SliceTime=None, ParamSetID=-1, **kwargs):
        """Function to add a new slice to the TimeLapse table in the group indicated.

        group       The group of the hdf5file that holds the tables to be added to
        SliceTime   Is the TimeStamp of the Slice (string)
        ParamSetID  Is the ID of the parameter set relating to this Slice.
                        (default=0: create new ParamSet)

        Additional key=value pairs will be added as parameters to the ParameterSet
                        with ID=ParamSetID. At present, values must be strings.

        BEWARE: The additional pairs are only added if the Slice was created.
        """
        SliceID = None
        if len(self.group.TimeLapse)>0:
            ix = self.group.TimeLapse.getWhereList('SliceTime=="{0}"'.format(SliceTime))
            if len(ix) > 0:
                SliceID = self.group.TimeLapse.SliceID[ix[0]]

        if SliceID is None:
            if len(self.group.TimeLapse)>0:
                SliceID = np.max(self.group.TimeLapse.cols.SliceID)+1
            else:
                SliceID = 0
            row = self.group.TimeLapse.row
            row['SliceID'] = SliceID
            row['SliceTime'] = SliceTime
            row['ParamSetID'] = ParamSetID
            row.append()
            self.group.TimeLapse.flush()

            if kwargs:
                try:
                    for k,v in list(kwargs.items()):
                        if ParamSetID == -1:
                            ParamSetID = self.add_parameter(k,v)
                        else:
                            self.add_parameter(k,v,ParamSetID)
                except:
                    print("problem adding parameter {0}={1}".format(k,v))
                    pass

        return SliceID

    def add_measurement(self, append=True, flush=True, **kwargs):
        if 'SliceID' not in kwargs:
            raise ValueError('SliceID argument must be provided.')
        
        # Check for SliceID in TimeSlice table
        ix = self.group.TimeSlice.getWhereList('SliceID=="{0}"'.format(kwargs['SliceID']))
        if len(ix) == 0:
            raise ValueError('Time Slice with SliceID {0} does not exist!'.format(kwargs['SliceID']))        
        
        result = super(H5TimeLapseGroup, self).add_measurement(append=append,
                                                       flush=flush, **kwargs)
        return result
        
#    Trying new implementation in TimeSeries, which should work globally
#    by means of passing all arguments into kwargs.
#
#    def add_sensor_property(self, SensorID=None, SliceID=0, TimeStamp=None, Name='', Value=None, Stdev=None, Masked=False append=True, flush=True):
#        row = super(H5TimeLapseGroup, self).add_sensor_property(SensorID=SensorID, 
#                                TimeStamp=TimeStamp, Name=Name, Value=Value, 
#                                Stdev=Stdev, Masked=Masked, 
#                                append=False, flush=False)
#        row['SliceID'] = SliceID
#        
#        if append:
#            row.append()
#            if flush:
#                self.group.SensorProperty.flush()



#    Trying new implementation in TimeSeries, which should work globally
#    by means of passing all arguments into kwargs.
#
#    def add_measurement(group, SliceID=0, MeasureID=None, DataTypeID=None, SensorEntityID=None, MeasureTime=None, Value=None, Stdev=None, SeqNum=None, append=True, flush=True):
#        """
#        group      The group of the hdf5file that holds the tables to be added to
#        MeasureID  The ID to use for the first measurement of this instance of
#                     the time series or time lapse. If None, the code will continue
#                     to increase from the maximum ID already in the table.
#
#        """
#
#        # DETERMINE MEASURE ID
#        if MeasureID is None:
#            if len(self.group.Measurement)>0:
#                MeasureID = np.max(self.group.Measurement.cols.MeasureID)+1
#            else:
#                MeasureID = 0
#
#        # Get the datatype of this measurement type
#        datatype = self.group._v_file.root.DataType.read_where(
#                                "Name == '{0}'".format(m))['DataTypeID']
#
#        # Add information to table
#        row = self.group.Measurement.row
#        row['MeasureID'] = MeasureID
#        row['SliceID'] = SliceID
#        row['DataTypeID'] = datatype
#        row['SensorEntityID'] = SensorEntityID
#        row['MeasureTime'] = MeasureTime
#        row['Value'] = Value
#        row['Stdev'] = Stdev
#        row['SeqNum'] = SeqNum
#        
#        if append:
#            row.append()
#            if flush:
#                # Flush all write operations to file
#                self.group.Measurement.flush()
#            return MeasureID
#        else:
#            return row
        
        
