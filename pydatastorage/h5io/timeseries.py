import os.path
import pdb
import numpy as np
import datetime as dt
import dateutil.parser

from tables import *


"""If a TimeSeries changes parameters along the way, it should be converted
into a TimeLapse measurement, which has the capability of attaching parameters
to a slice of measurements.
Another option is to change the TimeSeries definition to also be a sort of 
TimeLapse, where the slices corresponds to individual launches of the logger.
Even if the logger is relaunched with new measurement parameters, it could be
considered part of the same time series.
"""


#------------------------------------------------------------------------------
# PyTables Table definitions
#------------------------------------------------------------------------------

#class BaseSeriesMeasurement(IsDescription):
#    MeasureID = UInt64Col(pos=0)
#    TimeStamp = Int64Col(pos=1)
#    DataTypeID = UInt16Col(pos=2)
#    Value = Float64Col(pos=3, dflt=np.NaN)
#    Stdev = Float64Col(pos=4, dflt=np.NaN)
#    SeqNum = UInt32Col(pos=5, dflt=0)
#    Masked = BoolCol(pos=6, dflt=False)
#    # SensorEntityID = Int32Col(pos=7, dflt=-1)    # Commented because it is not used in all derived instances
#
#    
#class SeriesMeasurement(BaseSeriesMeasurement):
#    SensorID = Int32Col(pos=7, dflt=-1)
#    
#
#class SensorEntity(IsDescription):
#    SensorID = Int32Col(pos=0)
#    SensorType = StringCol(32, pos=2)
#    CoordX = Float64Col(pos=3, dflt=np.NaN)
#    CoordY = Float64Col(pos=4, dflt=np.NaN)
#    CoordZ = Float64Col(pos=5, dflt=np.NaN)
#
#
#class SensorProperty(IsDescription):
#    SensorID = Int32Col(pos=0)
#    TimeStamp = Int64Col(pos=1)
#    Name = StringCol(32, pos=2)
#    DataTypeID = UInt16Col(pos=3)
#    Value = Float64Col(pos=4, dflt=np.NaN)
#    Stdev = Float64Col(pos=5, dflt=np.NaN)
#    Masked = BoolCol(pos=6, dflt=False)    
#
#    
#
#class ParameterValue(IsDescription):
#    ParameterSetID = UInt64Col(pos=0)
#    DataTypeID = UInt16Col(pos=1)
#    Name = StringCol(32, pos=2)
#    Value = Float64Col(pos=3, dflt=np.NaN)
#    
#    
#class ParameterString(IsDescription):
#    ParameterSetID = UInt64Col(pos=0)
#    Name = StringCol(32, pos=1)
#    Value = StringCol(255, pos=2)
#
#    
#class DataFileList(IsDescription):
#    FileID = UInt32Col(pos=0)
#    FileName = StringCol(255, pos=1)
#    ImportComplete = BoolCol(pos=2)

    
#------------------------------------------------------------------------------
# PyDatastorage abstract BaseTable definitions
#------------------------------------------------------------------------------
    
class BaseTable(object):
    _name = ''
#    _type = None
    _title = ''
    _description = dict()
    
    
    _timeunit_multiplier = dict(us=1e-6,
                                ms=1e-3,
                                s=1.,
                                m=60.,
                                h=3600.,
                                d=86400.)
                                
    def __init__(self, group=None):
        self.group = group
        self.node = None
        
        if self._name in self.group._v_children:
            self.node = self.group._v_children[self._name]
        else:
            self.create()
            
        self.timeepoch = dateutil.parser.parse(
                                self.group._v_attrs['timeepoch'])
        
        self.timeunit = self.group._v_attrs['timeunit']
        
        self._expand_description()
    
    def _expand_description(self):
        """Walk the mro tree backwards and update the _description dict.
        Any keys with value None at the end, should be removed.
        """
        new_descr = dict()
        for cls in reversed(self.__class__.__mro__):
            if hasattr(cls, '_description'):
                new_descr.update(cls._description)
        
        for k, v in new_descr.items():
            if v is None:
                new_descr.pop(k)
        
        self._description = new_descr
        
        
    def create(self):
        self.node = self.group._v_file.createTable(self.group, self._name, 
                                                   self._description, 
                                                   self._title)
    
    def add(self):
        NotImplementedError()
    
    def update(self):
        NotImplementedError()
    
    def delete(self):
        NotImplementedError()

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
        

#------------------------------------------------------------------------------
# PyDatastorage derived Table definitions
#------------------------------------------------------------------------------
        
class BaseMeasurementTable(BaseTable):
    _name = 'Measurement'
#    _type = BaseSeriesMeasurement
    _title = 'Holds actual measurements'
    _description = dict(MeasureID = UInt64Col(pos=0),
                        TimeStamp = Int64Col(pos=1),
                        DataTypeID = UInt16Col(pos=2),
                        Value = Float64Col(pos=3, dflt=np.NaN),
                        Stdev = Float64Col(pos=4, dflt=np.NaN),
                        SeqNum = UInt32Col(pos=5, dflt=0),
                        Masked = BoolCol(pos=6, dflt=False))
                        # SensorEntityID = Int32Col(pos=7, dflt=-1)    # Commented because it is not used in all derived instances

                        
class SeriesMeasurementTable(BaseMeasurementTable):
    _name = 'Measurement'
#    _type = SeriesMeasurement
    _title = 'Holds actual measurements'
    _description = dict(SensorID = Int32Col(pos=7, dflt=-1))
                    
    
class SensorEntityTable(BaseTable):
    _name = 'Sensor'
#    _type = SensorEntity
    _title = 'Information about individual sensors'
    _description = dict(SensorID = Int32Col(pos=0),
                        SensorType = StringCol(32, pos=2),
                        CoordX = Float64Col(pos=3, dflt=np.NaN),
                        CoordY = Float64Col(pos=4, dflt=np.NaN),
                        CoordZ = Float64Col(pos=5, dflt=np.NaN))
    
    
class SensorPropertyTable(BaseTable):
    _name = 'SensorProperty'
#    _type = SensorProperty
    _title = "Properties of individual sensors, e.g. " + \
             "calibration values or contact resistances"
    _description = dict(SensorID = Int32Col(pos=0),
                        TimeStamp = Int64Col(pos=1),
                        Name = StringCol(32, pos=2),
                        DataTypeID = UInt16Col(pos=3),
                        Value = Float64Col(pos=4, dflt=np.NaN),
                        Stdev = Float64Col(pos=5, dflt=np.NaN),
                        Masked = BoolCol(pos=6, dflt=False))

    
class ParameterValueTable(BaseTable):
    _name = 'ParameterValue'
#    _type = ParameterValue
    _title = "Table of measurement parameter values. " + \
             "Could be information such as excitation " + \
             "time, number of repeats in an average etc."
    _description = dict(ParameterSetID = UInt64Col(pos=0),
                        DataTypeID = UInt16Col(pos=1),
                        Name = StringCol(32, pos=2),
                        Value = Float64Col(pos=3, dflt=np.NaN))

    
class ParameterStringTable(BaseTable):
    _name = 'ParameterString'
#    _type = ParameterString
    _title = "Table of measurement parameter strings." + \
             "Could be information about which file the " + \
             "measurement was loaded from, what " + \
             "measurement configuration was used etc."
    _description = dict(ParameterSetID = UInt64Col(pos=0),
                        Name = StringCol(32, pos=1),
                        Value = StringCol(255, pos=2))

             
class DataFileTable(BaseTable):
    _name = 'DataFile'
#    _type = DataFileList
    _title = "Holds names of data files that were " + \
             "imported, and a flag to show that import " + \
             "was successful."
    _description = dict(FileID = UInt32Col(pos=0),
                        FileName = StringCol(255, pos=1),
                        ImportComplete = BoolCol(pos=2))

    
#------------------------------------------------------------------------------
# DataSet definition
#------------------------------------------------------------------------------

class TimeSeriesDataSet(object):
    _tables = dict(Measurement = SeriesMeasurementTable, 
                   Sensor = SensorEntityTable, 
                   SensorProperty = SensorPropertyTable,
                   ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable, 
                   DataFile = DataFileTable)
                   
    def __init__(self, h5file=None, group=None, name="", path="", title="", timeepoch=None, timeunit=None):
        
        self.h5file = h5file
        self.group = group
        self.path = path
        self.name = name
        self.title = title
        self.timeepoch = None
        self.timeunit = timeunit
        
        if timeepoch is not None:
            if isinstance(timeepoch, (str, unicode)):
                self.timeepoch = dateutil.parser.parse(timeepoch)
            elif isinstance(timeepoch, dt.datetime):
                self.timeepoch = timeepoch
            else:
                raise TypeError('Unknown timeepoch type')
        
        if timeunit in ['us', 'ms', 's', 'm', 'h', 'd', '', None]:
            self.timeunit = timeunit
        else:
            raise ValueError('Unknonwn time unit specification')
        
        if not h5file and self.group:
            self.h5file = self.group._v_file
        
        if path and self.h5file and not group:
            if path in self.h5file:
                self.group = self.h5file.getNode(path)
            else:
                self.create()
        
        if self.group and self.name:
            try:
                self.group = self.group._v_children[self.name]
            except KeyError:
                self.create()
                
        if self.group:
            self.path = self.group._v_pathname
            self.title = self.group._v_attrs['TITLE']
#            if self.group._v_attrs['type'] != self.type:
#                raise TypeError('The group exists but has wrong type! '
#                                '({0})'.format(self.group._v_attrs['type']))
#            if self.SRID and self.group._v_attrs['SRID'] != self.SRID:
#                raise TypeError('The group exists but SRIDs do not match! '
#                                '(file: {0})'.format(self.group._v_attrs['SRID']))
            if self.timeepoch is not None:
                if (dateutil.parser.parse(self.group._v_attrs['timeepoch']) != 
                                          self.timeepoch):
                    raise ValueError('The group exists but timeepochs do not match! '
                                '(file: {0})'.format(self.group._v_attrs['timeepoch']))
            else:
                timeepoch = self.group._v_attrs['timeepoch']
                self.timeepoch = dateutil.parser.parse(timeepoch)
#                
#            if self.timeunit:
#                if self.group._v_attrs['timeunit'] != self.timeunit:
#                    raise TypeError('The group exists but timeunits do not match! '
#                                '(file: {0})'.format(self.group._v_attrs['timeunit']))
#            else:
#                self.timeunit = self.group._v_attrs['timeunit']

            for n, t in self._tables.items():
                #self.__dict__[n] = t(self.group)
                setattr(self, n, t(self.group))
        else:
            raise IOError('The group does not exist and could not be created!')
    
    def create(self):
        """Create a group based on the path or group+name stored in self, and 
        create appropriate tables in that group.
        
        """
        
        if self.group and self.name:
            self.group = self.h5file.createGroup(self.group, self.name, 
                                                 self.title)
        elif self.path:
            if self.path in self.h5file:
                raise ValueError('Group already exists!')
            
            path_to_parent, group_name = os.path.split(self.path)
            
            self.group = self.h5file.createGroup(path_to_parent, group_name, 
                                                 self.title)
        
        #self.group._v_attrs.type = self.type
        #self.group._v_attrs.SRID = self.SRID
        if self.timeepoch is not None:
            self.group._v_attrs.timeepoch = self.timeepoch.__str__()
        else:
            self.group._v_attrs.timeepoch = "2000-01-01 00:00:00+00:00"
        self.group._v_attrs.timeunit = self.timeunit or 's'

            
        