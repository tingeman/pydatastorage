from tables import *
import numpy as np
import re
import os.path
import datetime as dt
import dateutil.parser
from matplotlib.dates import num2date, drange

import pdb

"""
There are some deficiencies in the Matlab reading of pytables hdf5 files
See discussion and alternative m-file implementations in:

http://osdir.com/ml/python.pytables.user/2006-03/msg00052.html
http://webcache.googleusercontent.com/search?q=cache:http://wiki.scipy.org/Cookbook/hdf5_in_Matlab
https://groups.google.com/forum/#!topic/pydata/_DcLruAqh6k

"""

class SensorExistsError(Exception):
    pass

    
class BaseSeriesMeasurement(IsDescription):
    MeasureID = UInt64Col(pos=0)
    TimeStamp = Int64Col(pos=1)
    DataTypeID = UInt16Col(pos=2)
    Value = Float64Col(pos=3, dflt=np.NaN)
    Stdev = Float64Col(pos=4, dflt=np.NaN)
    SeqNum = UInt32Col(pos=5, dflt=0)
    Masked = BoolCol(pos=6, dflt=False)
    # SensorEntityID = Int32Col(pos=7, dflt=-1)    # Commented because it is not used in all derived instances

    
class SeriesMeasurement(BaseSeriesMeasurement):
    SensorID = Int32Col(pos=7, dflt=-1)

    
class SensorEntity(IsDescription):
    SensorID = Int32Col(pos=0)
    SensorType = StringCol(32, pos=2)
    CoordX = Float64Col(pos=3, dflt=np.NaN)
    CoordY = Float64Col(pos=4, dflt=np.NaN)
    CoordZ = Float64Col(pos=5, dflt=np.NaN)


class SensorProperty(IsDescription):
    SensorID = Int32Col(pos=0)
    TimeStamp = Int64Col(pos=1)
    Name = StringCol(32, pos=2)
    DataTypeID = UInt16Col(pos=3)
    Value = Float64Col(pos=4, dflt=np.NaN)
    Stdev = Float64Col(pos=5, dflt=np.NaN)
    Masked = BoolCol(pos=6, dflt=False)    

    
"""If a TimeSeries changes parameters along the way, it should be converted
into a TimeLapse measurement, which has the capability of attaching parameters
to a slice of measurements.
Another option is to change the TimeSeries definition to also be a sort of 
TimeLapse, where the slices corresponds to individual launches of the logger.
Even if the logger is relaunched with new measurement parameters, it could be
considered part of the same time series.
"""
class ParameterValue(IsDescription):
    ParameterSetID = UInt64Col(pos=0)
    DataTypeID = UInt16Col(pos=1)
    Name = StringCol(32, pos=2)
    Value = Float64Col(pos=3, dflt=np.NaN)
    
    
class ParameterString(IsDescription):
    ParameterSetID = UInt64Col(pos=0)
    Name = StringCol(32, pos=1)
    Value = StringCol(255, pos=2)

    
class DataFileList(IsDescription):
    FileID = UInt32Col(pos=0)
    FileName = StringCol(255, pos=1)
    ImportComplete = BoolCol(pos=2)
    
    
class H5TimeSeriesGroup(object):
    type = 'TimeSeries'

    _timeunit_multiplier = dict(us=1e-6,
                                ms=1e-3,
                                s=1.,
                                m=60.,
                                h=3600.,
                                d=86400.)
                      
    def __init__(self, h5file, group=None, path="", description="", SRID=None, 
                 timeepoch=None, timeunit=None):
        """Constructor method for H5TimeSeriesGroup class.
        
        """
        
        if not isinstance(h5file, File):
            raise TypeError('The h5file specified must be an open pytables File object.')
        
        self.h5file = h5file
        self.group = group
        self.path = path
        self.description = description
        self.SRID = SRID
        if timeepoch is not None:
            self.timeepoch = dateutil.parser.parse(timeepoch)
        else:
            timeepoch = None
        
        if timeunit in ['us', 'ms', 's', 'm', 'h', 'd', '', None]:
            self.timeunit = timeunit
        else:
            raise ValueError('Unknonwn time unit specification')
        
        # Check if name exists...
        if path:
            if path in h5file:
                self.group = h5file.getNode(path)
            else:
                self.create()
            
        if self.group:
            self.path = self.group._v_pathname
            self.description = self.group._v_attrs['TITLE']
            if self.group._v_attrs['type'] != self.type:
                raise TypeError('The group exists but has wrong type! '
                                '({0})'.format(self.group._v_attrs['type']))
            if self.SRID and self.group._v_attrs['SRID'] != self.SRID:
                raise TypeError('The group exists but SRIDs do not match! '
                                '(file: {0})'.format(self.group._v_attrs['SRID']))
            if self.timeepoch:
                if (dateutil.parser.parse(self.group._v_attrs['timeepoch']) != 
                                          self.timeepoch):
                    raise TypeError('The group exists but timeepochs do not match! '
                                '(file: {0})'.format(self.group._v_attrs['timeepoch']))
            else:
                timeepoch = self.group._v_attrs['timeepoch']
                self.timeepoch = dateutil.parser.parse(timeepoch)
                
            if self.timeunit:
                if self.group._v_attrs['timeunit'] != self.timeunit:
                    raise TypeError('The group exists but timeunits do not match! '
                                '(file: {0})'.format(self.group._v_attrs['timeunit']))
            else:
                self.timeunit = self.group._v_attrs['timeunit']
        else:
            raise IOError('The group does not exist and could not be created!')
        
        
        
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
        

        self.h5file.createTable(self.group, 'Measurement', SeriesMeasurement,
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
                                    
    def add_sensor(self, append=True, flush=True, **kwargs):
        """Add a sensor to the dataset. Provide all SensorEntity parameters as
        keyword arguments in call. Arguments not corresponding to table columns
        will be ignored.
        
        If a SensorID is not provided, the method will assign the next available
        value (max SensorID + 1). If a value is specified which is already in 
        table, an  error will be raised.
        
        """
        
        # Determine SensorID if not given in kwargs
        if not 'SensorID' in kwargs or kwargs['SensorID'] is None:
            if len(self.group.SensorEntity) > 0:
                kwargs['SensorID'] = np.max(self.group.SensorEntity.cols.SensorID)+1
            else:
                kwargs['SensorID'] = 0
        
        # Check for SensorID uniqueness
        if len(self.group.SensorEntity) > 0:
            ix = self.group.SensorEntity.getWhereList('SensorID=={0}'.format(kwargs['SensorID']))
            if len(ix) > 0:
                raise SensorExistsError('Sensor with SensorID {0} already exists!'.format(kwargs['SensorID']))
        
        # We have a valid unique SensorID, now add data
        row = self.group.SensorEntity.row
        cols = self.group.SensorEntity.cols._v_colnames
        for k in cols:
            if k in kwargs:
                row[k] = kwargs[k]
        
        if append:
            row.append()
            if flush:
                # Flush all write operations to file
                self.group.SensorEntity.flush()
            return kwargs['SensorID']
        else:
            return row

    def add_sensor_property(self, append=True, flush=True, **kwargs):
        """Add a sensor property to the dataset. Provide all SensorProperty 
        parameters as keyword arguments in call. Arguments not corresponding 
        to table columns will be ignored.
        
        If a SensorID is not provided, or if it does not exist in the
        SensorEntity table, an exception will be raised.
        
        Keyword argument 'Time' may be passed place of 'TimeStamp' in which
        case the string or datetime object is automatically converted. This is 
        the preferred use (don't convert and pass 'TimeStamp' yourself!).
        
        """
        if 'SensorID' not in kwargs:
            raise ValueError('SensorID argument must be provided.')
        
        # Check for SensorID in SensorEntity table
        ix = self.group.SensorEntity.getWhereList('SensorID=={0}'.format(kwargs['SensorID']))
        if len(ix) == 0:
            raise ValueError('Sensor with SensorID {0} does not exist!'.format(kwargs['SensorID']))
        
        # Get the datatype of this measurement type
        if 'DataTypeID' in kwargs:
            # Test if the specified ID is in DataType table
            if not self.has_datatypeid(kwargs['DataTypeID']):
                raise ValueError('DataType with ID {0} does not exist.'.format(kwargs['DataTypeID']))
        
        if 'Time' in kwargs:
            kwargs['TimeStamp'] = self.get_timestamp(kwargs.pop('Time', None))
        
        # Sensor exists, now add data
        row = self.group.SensorProperty.row
        cols = self.group.SensorProperty.cols._v_colnames
        for k in cols:
            if k in kwargs:
                row[k] = kwargs[k]
        
        if append:
            row.append()
            if flush:
                self.group.SensorProperty.flush()            
            
    def add_parameter(self, Name, Value, ParamSetID=None):
        """Add parameter to ParamSet table. If ParamSetID is None, a new parameter
        set will be started. The function always return the ParamSetID used.

        """
        if ParamSetID is None or ParamSetID == -1:
            if len(self.group.ParameterValue) > 0 or \
                    len(self.group.ParameterString) > 0:
                ParamSetID = np.max(
                    [np.max(self.group.ParameterString.cols.ParamSetID),
                     np.max(self.group.ParameterValue.cols.ParamSetID)])+1
                # The above may fail if one is empty!!!
            else:
                ParamSetID = 0

        string_type = True
        try:
            Value.strip()
        except:
            string_type = False

        kwargs = dict(ParamSetID=ParamSetID,
                      Name=Name,
                      Value=Value)
    
        if string_type:
            row = self.group.ParameterString.row
            for k,v in kwargs:
                row[k] = v
            row.append()
            self.group.ParameterString.flush()
        else:
            row = self.group.ParameterValue.row
            for k,v in kwargs:
                row[k] = v
            row.append()
            self.group.ParameterValue.flush()

        #row['ParamSetID'] = ParamSetID
        #row['Name'] = name
        #row['String'] = value
        
        return ParamSetID

    def add_measurement(self, append=True, flush=True, **kwargs):
        """
        MeasureID  The ID to use for the first measurement of this instance of
                     the time series or time lapse. If None, the code will continue
                     to increase from the maximum ID already in the table.
        DataTypeID

        """

        # DETERMINE MEASURE ID
        if not 'MeasureID' in kwargs or kwargs['MeasureID'] is None:
            if len(self.group.Measurement)>0:
                kwargs['MeasureID'] = np.max(self.group.Measurement.cols.MeasureID)+1
            else:
                kwargs['MeasureID'] = 0

        # Get the datatype of this measurement type
        if 'DataTypeID' in kwargs:
            # Test if the specified ID is in DataType table
            if not self.has_datatypeid(kwargs['DataTypeID']):
                raise ValueError('DataType with ID {0} does not exist.'.format(kwargs['DataTypeID']))
            
        # Add information to table
        row = self.group.Measurement.row
        cols = self.group.Measurement._v_colnames
        for k in cols:
            if k in kwargs:
                row[k] = kwargs[k]
        
        if append:
            row.append()
            if flush:
                # Flush all write operations to file
                self.group.Measurement.flush()
            return MeasureID
        else:
            return row

    def add_file(self, filename, flush=True):
        if self.has_file(filename):
            raise ValueError('DataSet already contains file {0}.'.format(filename))
        
        row = self.group.DataFileList.row
        row['FileName'] = filename
        
        if len(self.group.DataFileList)>0:
            FileID = np.max(self.group.DataFileList.cols.FileID)+1
        else:
            FileID = 0
        row['FileID'] = FileID
        
        row.append()
        if flush:
            self.h5file.flush()
            
        return FileID
        
    def has_file(self, filename):
        indices = self.group.DataFileList.getWhereList('FileName=="{0}"'.format(filename))
        if len(indices) == 0:
            return False
        else:
            return True
            
    def is_import_complete(self, FileID=None, filename=None):
        if FileID is not None:
            indices = self.group.DataFileList.getWhereList('FileID=={0}'.format(FileID))
        elif filename:
            indices = self.group.DataFileList.getWhereList('FileName=="{0}"'.format(filename))
        else:
            raise ValueError('No file identifier passed.')
        
        if len(indices) == 0:
            raise ValueError('File not found in DataFileList')
            
        return self.group.DataFileList[indices[0]]['ImportComplete']
        
    def set_import_complete(self, FileID=None, filename=None, flush=True):
        if FileID is not None:
            condition = 'FileID=={0}'.format(FileID)
            #rows = self.group.DataFileList.readWhere('FileID=={0}'.format(FileID))
        elif filename:
            condition = 'FileName=="{0}"'.format(filename)
            #rows = self.group.DataFileList.readWhere('FileName=="{0}"'.format(filename))
        else:
            raise ValueError('No file identifier passed.')

        # consider checking for row existence!
        
        for row in self.group.DataFileList.where(condition):
            row['ImportComplete'] = True
            row.update()

        self.group.DataFileList.flush()
        
        
    def get_datatypeid(self, **kwargs):
        if not kwargs:
            raise ValueError('No keyword arguments passed!')
            
        cols = ['Name', 'Symbol', 'Unit', 'Explanation']

        conditions = []
        for c in cols:
            if c in kwargs:
                conditions.append('({0}=="{1}")'.format(c, kwargs[c]))
        
        if not conditions:
            raise ValueError('Unknown keyword arguments passed!')
            
        cond = ' & '.join(conditions)
        rows = self.group._v_file.root.DataType.read_where(cond)
        if len(rows) == 0:
            raise ValueError('DataType with {0} does not exist.'.format(cond))
        elif len(rows) > 1:
            raise ValueError('Several DataTypes match {0}.'.format(cond))
            
        return rows['DataTypeID'][0]
    
    def has_datatypeid(self, datatypeid):
        # Test if the specified ID is in DataType table
        rows = self.group._v_file.root.DataType.read_where(
                    "DataTypeID == {0}".format(datatypeid))
        if len(rows) == 0:
            return False
        elif len(rows) > 1:
            raise ValueError('DataTypeID {0} is not unique in table!'.format(datatypeid))
        else:
            return True
    
    def _get_timemultiplier(self):
        return self._timeunit_multipliers[self.timeunit]
        
    def get_timestamp(self, datetime=None):
        """Convert the passed datetimes to timestamps according to the specified
        timeepoch and timeunit of the dataset. The timestamp is an integer value
        using the timeunit (us, ms, s, h, m, d) as base unit and maximum
        precision (using s as time unit will resolve only seconds, any fractions
        will be cut away).
        
        The datetime argument can be a string, a datetime.datetime object, or
        an iterable of datetime.datetime objects.
        
        If the timeepoch is timezone-offset aware, the datetime argument must
        also be timezone-offset aware.
        
        Using timezone-offsets (like '-03:00' instead of 'Europe/Copenhagen')
        ensures that no daylight savings time information is included.
        
        I recommend using UTC time (by definition has no dst) for the timeepoch
        of the dataset by appending '+00:00' to the epoch in the definition.
        
        """
        def _get_timestamp(datetime):
            # convert dt.datetime object to timestamp
            ts = (datetime-self.timeepoch).total_seconds()
            return long(ts*self._timeunit_multiplier[self.timeunit])
        
        iterable = True
        
        if isinstance(datetime, (str, unicode)):
            # parse string to datetime object
            datetime = [dateutil.parser.parse(datetime)]
            iterable=False
        
        elif not hasattr(datetime, '__iter__'):
            datetime = [datetime]
            iterable = False
            
        timestamp = []
        for ix in xrange(len(datetime)):
            datetime[ix] = _get_timestamp(datetime[ix])
            
        if iterable:    
            return datetime
        else:
            return datetime[0]
            
    def get_time(self, timestamp=None):
        """Convert the passed timestamps to datetimes according to the specified
        timeepoch and timeunit of the dataset. The timestamp is an integer value
        using the timeunit (us, ms, s, h, m, d) as base unit and maximum
        precision (using s as time unit will resolve only seconds, any fractions
        will be cut away).
        
        The timestamp argument should thus be an integer counting the number of
        timeunits from the timeepoch. The return value is a corresponding 
        datetime.datetime object.
        
        If the timeepoch is timezone-offset aware, resulting datetime argument 
        will also be timezone-offset aware.
        
        """
        def _get_time(timestamp):
            """convert timestamp to dt.datetime object"""
            if self.timeunit == 'd':
                t = dt.timedelta(days=timestamp)
            elif self.timeunit == 'h':
                t = dt.timedelta(hours=timestamp)
            elif self.timeunit == 'm':
                t = dt.timedelta(minutes=timestamp)
            elif self.timeunit == 's':
                t = dt.timedelta(seconds=timestamp)
            elif self.timeunit == 'ms':
                t = dt.timedelta(milliseconds=timestamp)
            elif self.timeunit == 'us':
                t = dt.timedelta(microseconds=timestamp)
                
            return t+self.timeepoch
        
        iterable = True
        
        if isinstance(timestamp, (str, unicode)):
            # parse string to datetime object
            timestemp = [dateutil.parser.parse(datestamp)]
            iterable=False
        
        elif not hasattr(timestamp, '__iter__'):
            timestamp = [timestamp]
            iterable = False
            
        for ix in xrange(len(timestamp)):
            timestamp[ix] = _get_time(timestamp[ix])
            
        if iterable:    
            return timestamp
        else:
            return timestamp[0]
        
        
        
        
    
    #    def add_sensor_property(self, SensorID=None, TimeStamp=None, Name='', Value=None, Stdev=None, Masked=False, append=True, flush=True):
#        row = self.group.SensorProperty.row
#        row['SensorID'] = SensorID
#        row['TimeStamp'] = TimeStamp
#        row['Name'] = Name
#        row['Value'] = Value
#        row['Stdev'] = Stdev
#        row['Masked'] = Masked
#        
#        if append:
#            row.append()
#            if flush:
#                self.group.SensorProperty.flush()