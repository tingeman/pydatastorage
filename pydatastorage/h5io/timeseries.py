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
# PyDatastorage abstract BaseTable definitions
#------------------------------------------------------------------------------
    
class BaseTable(object):
    """Base Table class intended for subclassing for specific tables.
    Handles creation and/or opening of a table in a hdf5 file using the
    pytables interface. It is meant for use as part of the h5io subpackage of 
    the pydatastorage package for storing geo-oriented data series in the form
    of timeseries or timelapse series.
    """
    
    # CLASS VARIABLES  --------------------------------------------------------
    _name = ''  # Name of the table in the h5file. Override in subclasses.
#    _type = None
    _title = ''  # Title of the table in the h5file. Override in subclasses.
    _description = dict()  # Column specification. Override in subclasses.
    _add_returns = None  # Name of parameter returned after adding a row.
                         # Override in subclasses.
    
    _timeunit_multiplier = dict(us=1e-6,
                                ms=1e-3,
                                s=1.,
                                m=60.,
                                h=3600.,
                                d=86400.)
    
    # METHODS  ----------------------------------------------------------------
    def __init__(self, group=None, parent=None):
        """Create a Table or open an existing table.

        Parameters
        ----------
        group : tables.group.Group
            A group in an open pytables hdf5 file. If the group contains a table
            with the name specified in self._name, this table will be opened and
            referenced by the new class instance. If the table does not exist,
            it will be created, and the new table referenced by the new class 
            instance.

        parent : h5io.bases.DataSet  (or decendant)
            Pointer to the data set class instance containing this table 
            class instance.
        
        Notes
        -----
        If overriding the __init__ method, Subclasses of BaseTable should call 
        the __init__ method of BaseTable, using the function 'super'. 
        Specifically this call must be done before accessing the _description 
        attribute, as this will be updated to reflect any columns defined in any
        parent class of the current subclass. See method _expand_description for
        further information.
        """
        self.parent = parent
        self.group = group
        self.node = None
        
        # expand the _description dictionary with keys from parent classes
        self._expand_description()
        
        if self._name in self.group._v_children:
            # Reference existing table ...
            self.node = self.group._v_children[self._name]
        else:
            # ... or create new table, if it does not exist.
            self.create()
        
        # Get needed attributes from the group.
        self.timeepoch = dateutil.parser.parse(
                                self.group._v_attrs['timeepoch'])
        self.timeunit = self.group._v_attrs['timeunit']
        
    
    def _expand_description(self):
        """Walk the mro (method resolution order) tree backwards and update the 
        _description dict. Effectually, this searches the tree of inheritance
        from base class through all levels of subclasses, and adds all defined 
        columns to the _description dict. Columns defined in parent classes, are
        thus overridden by columns (with identical names) defined in subclasses.
        
        Notes
        -----
        Any keys with value None when walk is completed is removed. This
        functionality can be used to remove columns defined in a parent class
        but not needed in the subclass.
        """
        new_descr = dict()
        # Walk the mro tree in reversed order and add key-value pairs
        # to the dict
        for cls in reversed(self.__class__.__mro__):
            if hasattr(cls, '_description'):
                new_descr.update(cls._description)
        
        # Remove any keys with value None from the final dict.
        for k, v in new_descr.items():
            if v is None:
                new_descr.pop(k)
        
        # Set the instance variable
        self._description = new_descr
        
        
    def create(self):
        """Create the table in the hdf5 file group referenced by the instance.
        """
        self.node = self.group._v_file.createTable(self.group, self._name, 
                                                   self._description, 
                                                   self._title)
    
    def clear(self):
        """Clear the table (remove all rows). This is presently accomplished by
        deleting and recreating the entire table.
        """
        self.node.remove()
        self.create()
        self.group._v_file.flush()
    
    def add(self, append=True, flush=True, **kwargs):
        """Add (append) a row to the table.
        
        The add method may be overridden in subclasses, e.g. to add checks for
        specific arguments. It is encuraged to call the BaseTable.add method
        through the 'super' function to perform the actual add/append operation.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.
            
        kwargs : key=value pairs
            Keys are the names of columns/fields to populate, values are the 
            corresponding values to assign to the column/field. Keys not
            corresponding to columns in the table will be ignored.
            
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        row = self.node.row
        # iterate over the columns of the table, and add the corresponding key
        # value pairs from kwargs, if they exist.
        cols = self.node.cols._v_colnames
        for k in cols:
            if k in kwargs:
                row[k] = kwargs[k]
        
        # append and flush if requested.
        if append:
            row.append()
            if flush:
                # Flush all write operations to file
                self.node.flush()
        else:
            return row
        
        if isinstance(self._add_returns, (str, unicode)):
            return kwargs[self._add_returns]
        else:
            return self._add_returns
        
    def update(self):
        """Update a row of the table with new values.
        
        May be implemented by subclasses.
        """
        raise NotImplementedError()
    
    def delete(self):
        """Delete a row of the table.
        
        May be implemented by subclasses.
        """
        raise NotImplementedError()

    def __len__(self):
        """Return the number of rows in the table."""
        return len(self.node)
        
    def get_timestamp(self, datetime=None):
        """Convert the passed datetimes to timestamps according to the specified
        timeepoch and timeunit of the dataset. The timestamp is an integer value
        using the timeunit (us, ms, s, hours, minutes, days) as base unit and 
        maximum precision (using s as time unit will resolve only seconds, any 
        fractions will be cut away).
        
        Parameters
        ----------
        datetime : string  or  (iterable of) datetime.datetime object(s)
            If a string is passed, it must be parsable by the dateutil.parser
            parse function. The string format "2000-01-01 01:01:01+01:00" is
            preferred. Both string and datetime objects must be time zone aware
            if the timeepoch specified for the dataset is timezone aware.
            If an iterable is passed, the elements must be datetime.datetime
            objects.
                
        Returns
        -------
        timestamp :  (list of) long(s)
            Integer representing the number of time units (us, ms, s, h, m, d 
            as specified for the dataset) since the timeepoch.
            If an iterable was passed to the method, a list of timestamps will
            be returned.
            
        Notes
        -----
        If the timeepoch is timezone-offset aware, the datetime argument must
        also be timezone-offset aware.
        
        Using timezone-offsets (like '-03:00' instead of 'Europe/Copenhagen')
        ensures that no daylight savings time information is included.
        
        It is recommended to use UTC time (by definition has no dst) for the 
        timeepoch of the dataset by appending '+00:00' to the epoch in the 
        definition.        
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
        using the timeunit (us, ms, s, hours, minutes, days) as base unit and 
        maximum precision (using s as time unit will resolve only seconds, any 
        fractions will be cut away).
        
        Parameters
        ----------
        timestamp : int  or  long  (or similar)
            An integer representing the number of timeunits from the timeepoch. 
            
        Returns
        -------
        datetime : datetime.datetime object
            The datetime object resulting from adding the number of timeunits
            specified by timestamp to the datetime represented by the timeepoch
            of the dataset.
            
        Notes
        -----
        If the timeepoch is timezone-offset aware, resulting datetime will also 
        be timezone-offset aware.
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
        """Make a lookup for a DataTypeID in the DataType table located at the
        root of the hdf5 file.
        
        Parameters
        ----------
        kwargs : key=value pairs
            Each key is one of ['Name', 'Unit', 'Symbol', 'Explanation']. The
            method will look up the DataTypeID corresponding to the combination
            of keys and values. E.g. Name='R' will look up the DataTypeID of 
            a resistance measurement.
        
        Returns
        -------
        DataTypeID : int
            The DataTypeID of the row returned by the lookup operation.
        """
        if not kwargs:
            raise ValueError('No keyword arguments passed!')
            
        cols = ['Name', 'Symbol', 'Unit', 'Explanation']
        
        # Create the where condition
        conditions = []
        for c in cols:
            if c in kwargs:
                conditions.append('({0}=="{1}")'.format(c, kwargs[c]))
        
        if not conditions:
            raise ValueError('Unknown keyword arguments passed!')
            
        cond = ' & '.join(conditions)
        
        # Now perform the lookup
        rows = self.group._v_file.root.DataType.read_where(cond)
        
        # Raise errors if no or too many rows are returned (there should not be
        # more than one)
        if len(rows) == 0:
            raise ValueError('DataType with {0} does not exist.'.format(cond))
        elif len(rows) > 1:
            raise ValueError('Several DataTypes match {0}.'.format(cond))
        
        return rows['DataTypeID'][0]
       
    def exists(self, key, value, table=None):
        """Check for existence of a certain value in a specific column of a 
        table.
        
        Parameters
        ----------
        key : string or unicode
            The name of the column to search.
        value : string  or  numeric  or boolean  depending on column
            The value to look for.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
        
        Returns
        -------
        flag : boolean
            True if the value is found, False if it is not found.
        """
        
        # create the where condition
        if isinstance(value, (str, unicode)):
            condition = '{0} == "{1}"'.format(key, value)
        else:
            condition = '{0} == {1}'.format(key, value)
        
        # perform the lookup
        if table is None:
            try:
                ix = self.node.getWhereList(condition)
            except NotImplementedError:
                # if this is Int64Col or other column type not supported in
                # conditions, do it in pure python
                return value in self.node.col(key)
        else:
            try:
                ix = table.getWhereList(condition)
            except NotImplementedError:
                # if this is Int64Col or other column type not supported in
                # conditions, do it in pure python
                return value in table.col(key)
        
        if len(ix) == 0:
            return False
        else:
            return True
            
    def get_next_id(self, key, table=None):
        """Return the next available id for the specified index column, by
        adding one to the maximum value stored in the column.
        
        Parameters
        ----------
        key : string  or  unicode
            The name of the index column.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
        """
        if table is None:
            table = self.node

        # is the flush necessary?
        # table.flush()

        if len(table)>0:
            return np.max(table.cols.__dict__[key])+1
        else:
            return 0
            
    def get_max_id(self, key, table=None):
        """Return the maximum value of the id in the specified index column.
        
        Parameters
        ----------
        key : string  or  unicode
            The name of the index column.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
        """
        if table is None:
            table = self.node

        # is the flush necessary?
        # table.flush()

        if len(table)>0:
            return np.max(table.cols.__dict__[key])
        else:
            raise ValueError('No rows in table.')
                

#------------------------------------------------------------------------------
# PyDatastorage derived Table definitions
#------------------------------------------------------------------------------
        
class BaseMeasurementTable(BaseTable):
    """A base class for Measurement Table, meant for subclassing to define
    time series measurements and time lapse measurements.
    """
    _name = 'Measurement'
    _title = 'Holds actual measurements'
    _description = dict(MeasureID = UInt64Col(pos=0),
                        TimeStamp = Int64Col(pos=1),
                        DataTypeID = UInt16Col(pos=2),
                        Value = Float64Col(pos=3, dflt=np.NaN),
                        Stdev = Float64Col(pos=4, dflt=np.NaN),
                        SeqNum = UInt32Col(pos=5, dflt=0),
                        Masked = BoolCol(pos=6, dflt=False))
                        # SensorEntityID is commented because it is not used 
                        # in all subclasses
                        # SensorEntityID = Int32Col(pos=7, dflt=-1)    
    _add_returns = 'MeasureID'

    def add(self, **kwargs):
        """Add (append) measurement to the dataset.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        MeasureID : int
            The ID of the measurement of the row to be added. If the parameter
            is None or missing, the next available (unused) id will be used.
            
        TimeStamp : int  (required)
            An integer representing the number of timeunits from the timeepoch.
        
        DataTypeID : int  (required)
            An integer representing the DataTypeID of a row in the DataType 
            table (located at the root of the hdf5 file) describing the datatype
            of the measurement to add.
            
        Value : float  (required)
            The measured value (can be numpy.nan)
        
        Stdev : float
            The standard deviation of value (can be numpy.nan)
        
        SeqNum : int
            If the value is part of a 'sub-series' of measurements, the SeqNum
            parameter is used to identify the order of the measured values.
            Could be used for the timegates of Induced Polarization measurements
            or similar that are considered one measurement in time, but consists
            of several sequentially measured values.
        
        Masked : boolean
            A boolean flag to indicate if the value stored in the row should be
            masked (e.g. due to measurement errors) in the final representation.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the
            value of the field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        
        # Determine MeasureID
        if not 'MeasureID' in kwargs or kwargs['MeasureID'] is None:
            if len(self.node)>0:
                self.node.flush()
                kwargs['MeasureID'] = self.get_next_id('MeasureID')
            else:
                kwargs['MeasureID'] = 0
        
        # Check that TimeStamp is given
        if not 'TimeStamp' in kwargs:
            raise TypeError('Required keyword argument "TimeStamp" must be '
                            'included in the call to SensorProperty.add!')
        elif kwargs['TimeStamp'] is None:
            raise ValueError('Required keyword argument "TimeStamp" must '
                'have integer value in the call to SensorProperty.add!')

        
        return super(BaseMeasurementTable, self).add(**kwargs)

    
class SeriesMeasurementTable(BaseMeasurementTable):
    _name = 'Measurement'
    _title = 'Holds actual measurements'
    _description = dict(SensorID = Int32Col(pos=7, dflt=-1))
    _add_returns = 'MeasureID'
    
    def add(self, **kwargs):
        """Add (append) measurement to the dataset.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        MeasureID : int
            The ID of the measurement of the row to be added. If the parameter
            is None or missing, the next available (unused) id will be used.
            
        SensorID : int   (required)
            The ID of the sensor used to collect the measurement to be added.
            The SensorID is required and must be available in the Sensor table.
            
        TimeStamp : int  (required)
            An integer representing the number of timeunits from the timeepoch.
        
        DataTypeID : int  (required)
            An integer representing the DataTypeID of a row in the DataType 
            table (located at the root of the hdf5 file) describing the datatype
            of the measurement to add.
            
        Value : float  (required)
            The measured value (can be numpy.nan)
        
        Stdev : float
            The standard deviation of value (can be numpy.nan)
        
        SeqNum : int
            If the value is part of a 'sub-series' of measurements, the SeqNum
            parameter is used to identify the order of the measured values.
            Could be used for the timegates of Induced Polarization measurements
            or similar that are considered one measurement in time, but consists
            of several sequentially measured values.
        
        Masked : boolean
            A boolean flag to indicate if the value stored in the row should be
            masked (e.g. due to measurement errors) in the final representation.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        
        # Check for sensor with SensorID
        if not 'SensorID' in kwargs or kwargs['SensorID'] is None:
            raise TypeError('Required keyword argument "SensorID" must be '
                                'included in the call to Measurement.add!')
        
        elif not self.exists('SensorID', kwargs['SensorID'], 
                             table=self.group.Sensor):
            err_str = 'Sensor with SensorID {0} does not exist.'
            err_str = err_str.format(kwargs['SensorID'])
            raise ValueError(err_str)
        
        return super(SeriesMeasurementTable, self).add(**kwargs)
        
    
class SensorEntityTable(BaseTable):
    _name = 'Sensor'
    _title = 'Information about individual sensors'
    _description = dict(SensorID = Int32Col(pos=0),
                        SensorType = StringCol(32, pos=2),
                        CoordX = Float64Col(pos=3, dflt=np.NaN),
                        CoordY = Float64Col(pos=4, dflt=np.NaN),
                        CoordZ = Float64Col(pos=5, dflt=np.NaN))
    _add_returns = 'SensorID'
    
    def add(self, **kwargs):
        """Add (append) a Sensor for the dataset, describing its type and
        geographic location.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        SensorID : int   (required)
            The ID of the sensor to be added. If the parameter is None or 
            missing, the next available (unused) id will be used.
            
        SensorType : string (length 32 characters)
            A string describing the type of sensor, e.g. 'Thermistor', 'pt100'
            or similar.
        
        CoordX : float
        CoordY : float
        CoordZ : float
            Floating point representation of the coordinate of the location of 
            the sensor. Coordinates should be specified in correspondence with
            the Spatial Reference ID defined for the DataSet. There is presently
            no automatic checking of this.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        if not 'SensorID' in kwargs or kwargs['SensorID'] is None:
#            if len(self)>0:
            kwargs['SensorID'] = self.get_next_id('SensorID')
#            else:
#                kwargs['SensorID'] = 0
        
        elif self.exists('SensorID', kwargs['SensorID']):
            err_str = 'Sensor with SensorID {0} already exists.'
            err_str = err_str.format(kwargs['SensorID'])
            raise ValueError(err_str)
        
        return super(SensorEntityTable, self).add(**kwargs)
        
            
    
class SensorPropertyTable(BaseTable):
    _name = 'SensorProperty'
    _title = "Properties of individual sensors, e.g. " + \
             "calibration values or contact resistances"
    _description = dict(SensorID = Int32Col(pos=0),
                        TimeStamp = Int64Col(pos=1),
                        Name = StringCol(32, pos=2),
                        DataTypeID = UInt16Col(pos=3),
                        Value = Float64Col(pos=4, dflt=np.NaN),
                        Stdev = Float64Col(pos=5, dflt=np.NaN),
                        Masked = BoolCol(pos=6, dflt=False))
    _add_returns = 'SensorID'
    
    def add(self, **kwargs):
        """Add (append) a sensor property to the table. A sensor property is a
        numeric value, which could represent e.g. calibration values for the
        specified sensor.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        SensorID : int   (required)
            The ID of the sensor to which the property refer.
            The SensorID is required and must be available in the Sensor table.
            
        TimeStamp : int  (required)
            An integer representing the number of timeunits from the timeepoch.
        
        Name : string  (length 32 characters)
            The name of the property, e.g. 'Ice-bath calibration', 'FocusOneECR'
            or similar.
            
        DataTypeID : int  (required)
            An integer representing the DataTypeID of a row in the DataType 
            table (located at the root of the hdf5 file) describing the datatype
            of the property to add.
            
        Value : float  (required)
            The property value (can be numpy.nan)
        
        Stdev : float
            The standard deviation of the property value (can be numpy.nan)
        
        Masked : boolean
            A boolean flag to indicate if the value stored in the row should be
            masked (e.g. due to measurement errors) in the final representation.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        
        # Check that TimeStamp is given
        if not 'TimeStamp' in kwargs:
            raise TypeError('Required keyword argument "TimeStamp" must be '
                            'included in the call to SensorProperty.add!')
        elif kwargs['TimeStamp'] is None:
            raise ValueError('Required keyword argument "TimeStamp" must '
                'have integer value in the call to SensorProperty.add!')
            
        # Check for sensor with SensorID
        if not 'SensorID' in kwargs or kwargs['SensorID'] is None:
            raise TypeError('Required keyword argument "SensorID" must be '
                            'included in the call to SensorProperty.add!')
        
        elif not self.exists('SensorID', kwargs['SensorID'], 
                             table=self.group.Sensor):
            err_str = 'Sensor with SensorID {0} does not exist.'
            err_str = err_str.format(kwargs['SensorID'])
            raise ValueError(err_str)
        
        return super(SensorPropertyTable, self).add(**kwargs)
            
    
class ParameterValueTable(BaseTable):
    _name = 'ParameterValue'
    _title = "Table of measurement parameter values. " + \
             "Could be information such as excitation " + \
             "time, number of repeats in an average etc."
    _description = dict(ParameterSetID = UInt64Col(pos=0),
                        DataTypeID = UInt16Col(pos=1),
                        Name = StringCol(32, pos=2),
                        Value = Float64Col(pos=3, dflt=np.NaN))
    _add_returns = 'ParameterSetID'
    
    def add(self, **kwargs):
        """Add (append) a parameter (value) to the table. A parameter value of 
        the dataset is numeric value, which could represent e.g. settings
        of the datalogger/instrument e.g. the number of repetitions or stacks,
        the frequency of the measurement, or similar. Parameters are considered
        constant for the entire timeseries. If they change with time, they
        should be stored as measurements in the timeseries (or the timeseries
        possibly considered a timelapse series).
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        ParameterSetID : int   
            The ID of the parameter set of the parameter to be added. 
            If none is specified, the next available id (considering both the
            ParameterValue and ParameterString tables) will be used.
            ParameterSetIDs are not really necessary for TimeSeries where 
            parameters are considered constant. But it is used in TimeLapse data 
            sets (subclassed from TimeSeries data sets) where they may change 
            with each time slice.
        
        Name : string  (length 32 characters)
            The name of the parameter.
            
        DataTypeID : int  (required)
            An integer representing the DataTypeID of a row in the DataType 
            table (located at the root of the hdf5 file) describing the datatype
            of the parameter to add.
            
        Value : float  (required)
            The parameter value (can be numpy.nan)
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        if not 'ParameterSetID' in kwargs or kwargs['ParameterSetID'] is None:
            kwargs['ParameterSetID'] = self.get_next_id('ParameterSetID')
        
        return super(ParameterValueTable, self).add(**kwargs)
    
    def get_next_id(self, key=None):
        """Return the next available ParameterSetID, considering both the 
        ParameterValue and ParmaterString tables. Takes the maximum value 
        of the ParameterSetID column of the two tables and adds 1.

        Returns
        -------
        ParameterSetID : int
            Next available ParameterSetID.
        """
        
        # Must also look in ParameterString table to get next value...
        id1 = super(ParameterValueTable, self).get_next_id('ParameterSetID')
        id2 = super(ParameterValueTable, self).get_next_id('ParameterSetID', 
                                                    self.group.ParameterString)
        return np.max([id1, id2])
            
class ParameterStringTable(BaseTable):
    _name = 'ParameterString'
    _title = "Table of measurement parameter strings." + \
             "Could be information about which file the " + \
             "measurement was loaded from, what " + \
             "measurement configuration was used etc."
    _description = dict(ParameterSetID = UInt64Col(pos=0),
                        Name = StringCol(32, pos=1),
                        Value = StringCol(255, pos=2))
    _add_returns = 'ParameterSetID'

    def add(self, **kwargs):
        """Add (append) a parameter string to the table. A parameter string of 
        the dataset is string, which could represent e.g. a settings
        of the datalogger/instrument, a serial number, or similar.
        Parameters are considered constant for the entire timeseries. If they 
        change with time, they should be stored as measurements in the 
        timeseries (or the timeseries possibly considered a timelapse series).
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        ParameterSetID : int   
            The ID of the parameter set of the parameter to be added. 
            If none is specified, the next available id (considering both the
            ParameterValue and ParameterString tables) will be used.
            ParameterSetIDs are not really necessary for TimeSeries where 
            parameters are considered constant. But it is used in TimeLapse data 
            sets (subclassed from TimeSeries data sets) where they may change 
            with each time slice.
        
        Name : string  (length 32 characters)
            The name of the parameter.
            
        Value : string  (length 255 characters)
            The parameter string.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        if not 'ParameterSetID' in kwargs or kwargs['ParameterSetID'] is None:
            kwargs['ParameterSetID'] = self.get_next_id('ParameterSetID')
        
        return super(ParameterStringTable, self).add(**kwargs)
    
    def get_next_id(self, key=None):
        """Return the next available ParameterSetID, considering both the 
        ParameterValue and ParmaterString tables. Takes the maximum value 
        of the ParameterSetID column of the two tables and adds 1.

        Returns
        -------
        ParameterSetID : int
            Next available ParameterSetID.
        """
    
        # Must also look in ParameterValue table to get next value...
        id1 = super(ParameterStringTable, self).get_next_id('ParameterSetID')
        id2 = super(ParameterStringTable, self).get_next_id('ParameterSetID', 
                                                    self.group.ParameterValue)
        return np.max([id1, id2])
    
             
class DataFileTable(BaseTable):
    _name = 'DataFile'
    _title = "Holds names of data files that were " + \
             "imported, and a flag to show that import " + \
             "was successful."
    _description = dict(FileID = UInt32Col(pos=0),
                        FileName = StringCol(255, pos=1),
                        ImportComplete = BoolCol(pos=2))
    _add_returns = 'FileID'
    
    def add(self, **kwargs):
        """Add (append) a file to the FileList table. The file list is intended
        as a means of keeping track of which datafiles have been imported to the
        time series. It is up to the user/parser whether this functionality is
        used for a particular dataset.
        If used, the parser should add the filename of the file to be added,
        before adding data to the other tables, and set ImportComplete to False
        (default). Once all data from the file have been added succesfully, 
        the ImportComplete flag should be changed to True using the
        set_import_complete method.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        FileID : int
            A unique FileID is assigned to the file, if None is specified.
            If FileID is specified, it must be unique, or an error will be
            raised.
            
        FileName : string  (length 255 characters)
            The name of the file from which data will be added. The FileName 
            may include path components.
            
        ImportComplete : boolean
            Boolean flag indicating if the file import operation was success-
            fully completed.
        
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        if not 'FileID' in kwargs or kwargs['FileID'] is None:
            kwargs['FileID'] = self.get_next_id('FileID')
        
        return super(DataFileTable, self).add(**kwargs)
    
    def set_import_complete(self, file_id, value):
        """Set the ImportComplete flag for the File identified by FileID. 
        The flag may be set to True or False.
        
        Parameters
        ----------
        file_id : int
            The FileID of the File to update.
        Value : boolean
            The value of the flag to set (True/False).
        """
        if value not in [True, False, 0, 1]:
            raise ValueError('Value argument must be boolean True or False.')
        
        for row in self.node.where('FileID == {0}'.format(file_id)):
            row['ImportComplete'] = value
            row.update()
        self.node.flush()

        
#------------------------------------------------------------------------------
# ParameterSetWrapper definition
#------------------------------------------------------------------------------

class  ParameterSetWrapper(object):
    """A wrapper class to encompas both the ParameterValue and ParameterString
    tables, so that the user can just access the ParameterSet instance, and 
    add string or value parameters through one interface.
    """
    _tables = dict(ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable)
                   
    def __init__(self, group=None, parent=None):
        """Create or open the ParameterValue and ParameterString Tables for the
        dataset and make them available through this common interface.

        Parameters
        ----------
        group : tables.group.Group
            A group in an open pytables hdf5 file. If the group contains one or
            both of the tables, these table will be opened and
            referenced by the new class instance. If the tables do not exist,
            they will be created, and the new tables referenced by the new class 
            instance.
        """
        self.parent = parent
        self.group = group
        self.node = None
        
        for n, t in self._tables.items():
            setattr(self, n, t(group=self.group, parent=parent))
        
    def add(self, **kwargs):
        """Add (append) a parameter value or string to the data set. A parameter
        maybe either a numeric value or a string, e.g. representing some
        settings of the datalogger/instrument used to collect the time-series.
        Parameters are considered constant for the entire timeseries. 
        If they change with time, they should be stored as measurements in the 
        timeseries (or the timeseries possibly considered a timelapse series).
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        ParameterSetID : int   
            The ID of the parameter set of the parameter to be added. 
            If none is specified, the next available id (considering both the
            ParameterValue and ParameterString tables) will be used.
            ParameterSetIDs are not really necessary for TimeSeries where 
            parameters are considered constant. But it is used in TimeLapse data 
            sets (subclassed from TimeSeries data sets) where they may change 
            with each time slice.
        
        Name : string  (length 32 characters)
            The name of the parameter.
        
        IF THE VALUE IS A NUMERIC:
        
        DataTypeID : int  (required)
            An integer representing the DataTypeID of a row in the DataType 
            table (located at the root of the hdf5 file) describing the datatype
            of the parameter to add.
            
        Value : float  (required)
            The parameter value (can be numpy.nan)
        
        IF THE VALUE IS A STRING:
        
        Value : string  (length 255 characters)
            The parameter string.
            
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        if isinstance(kwargs['Value'], (str,unicode)):
            return self.ParameterString.add(**kwargs)
        else:
            return self.ParameterValue.add(**kwargs)
    
    def get(self, ParameterSetID):
        """Returns all parameters (both values and strings) referenced by the 
        specified ParameterSetID.
        
        Parameters
        ----------
        ParameterSetID : int
            The ParameterSetID for which parameters are to be returned.
            
        Returns
        -------
        result : list
            List of dictionaries, each dict representing one parameter entry.
            The dictionaries have the keys ['Name', 'DataTypeID', 'Value'] if
            the value is a numeric, and ['Name', 'Value'] if value is a string.
        """
        
        # return a list of rows
        #result = []
        #condition = 'ParameterSetID=={0}'.format(ParameterSetID)
        ##for row in self.ParameterString.node.read_where(condition):
        #for row in self.ParameterString.node:
        #    if row['ParameterSetID'] == ParameterSetID:
        #        result.append(row.fetch_all_fields())
        ##for row in self.ParameterValue.node.read_where(condition):
        #for row in self.ParameterValue.node:
        #    if row['ParameterSetID'] == ParameterSetID:
        #        result.append(row.fetch_all_fields())
        #return result
        
        # return a dict, which means Names must be unique
        #result = dict()
        #condition = 'ParameterSetID=={0}'.format(ParameterSetID)
        ##for row in self.ParameterString.node.read_where(condition):
        #for row in self.ParameterString.node:
        #    if row['ParameterSetID'] == ParameterSetID:
        #        fullrow = row.fetch_all_fields()
        #        result[fullrow['Name']] = fullrow['Value']
        ##for row in self.ParameterValue.node.read_where(condition):
        #for row in self.ParameterValue.node:
        #    if row['ParameterSetID'] == ParameterSetID:
        #        fullrow = row.fetch_all_fields()
        #        r = dict(Value = fullrow['Value'],
        #                 DataTypeID = fullrow['DataTypeID'])
        #        result[fullrow['Name']] = r
        #return result
        
        # return a list of dicts
        result = []
        condition = 'ParameterSetID=={0}'.format(ParameterSetID)
        #for row in self.ParameterString.node.read_where(condition):
        for row in self.ParameterString.node:
            if row['ParameterSetID'] == ParameterSetID:
                fullrow = row.fetch_all_fields()
                r = dict(Name = fullrow['Name'],
                         Value = fullrow['Value'])
                result.append(r)
        #for row in self.ParameterValue.node.read_where(condition):
        for row in self.ParameterValue.node:
            if row['ParameterSetID'] == ParameterSetID:
                fullrow = row.fetch_all_fields()
                r = dict(Name = fullrow['Name'],
                         Value = fullrow['Value'],
                         DataTypeID = fullrow['DataTypeID'])
                result.append(r)
        return result
        
        
#------------------------------------------------------------------------------
# DataSet definition
#------------------------------------------------------------------------------

class TimeSeriesDataSet(object):
    """Defines and creates/opens a TimeSeriesDataSet."""
    _tables = dict(Measurement = SeriesMeasurementTable, 
                   Sensor = SensorEntityTable, 
                   SensorProperty = SensorPropertyTable,
                   ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable,
                   ParameterSet = ParameterSetWrapper,
                   DataFile = DataFileTable)
                   
    def __init__(self, h5file=None, group=None, name="", path="", title="", timeepoch=None, timeunit=None):
        """Create or open a TimeSeriesDataSet.

        Parameters
        ----------
        h5file : tables.file.File object (must be open)
            An open pytables file object representing a hdf5 file. If a group 
            is passed, the h5file may be omitted.
            
        group : tables.group.Group
            A TimeSeriesDataSet group in an open pytables hdf5 file. The group
            and contained tables will be opened and referenced by the new class 
            instance.
            
        name : string
            Name of the TimeSeriesDataSet. If the name parameter is passed, 
            the class instance will look for a group with this name hanging
            under the group specified in the group parameter. If such a group is
            present, the TimeSeriesDataSet will be configured to point the the
            respective tables of this group. If it does not exist, the group and
            tables will be created.
            
        path : string
            If the group parameter is not specified, the path parameter is used
            to determine the location of the dataset (in this case the name
            parameter is not used). path must specify the full path to the
            dataset. If it does not exist, corresponding groups and tables will
            be created.
        
        title : string
        
        timeepoch : string  or datetime.datetime object
            The base time for the data set. All TimeStamps represent the number
            of time units (us, ms, s, hours, minutes or days) elapsed since the
            time epoch. If a string is passed, it must be parseable by
            dateutil.parser.parse.
            
        timeunit : string  (length 2 character)
            The time unit used to track the time elapsed since the epoch.
            Must be one of ['us', 'ms', 's', 'h', 'm', 'd']. 
        
        Notes
        -----
        It is recommended to use a timezone-offset aware UTC time (by definition
        has no dst) for the timeepoch of the dataset. This can be done by 
        specifying a string like "2000-01-01 00:00:00+00:00".
        
        It should be up to the user to apply the final timezone formatting,
        depending on the context of the presentation of the data.
        """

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
                setattr(self, n, t(group=self.group, parent=self))
        else:
            raise IOError('The group does not exist and could not be created!')
    
    def create(self):
        """Create a group in the hdf5 file referenced by the class instance, 
        based on the path or group+name stored in self. Then create appropriate 
        tables in that group.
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

            
        