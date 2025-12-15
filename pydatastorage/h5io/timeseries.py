import os.path
import pdb
import numpy as np
import datetime as dt
import dateutil.parser

from tables import *

from .bases import BaseTable, BaseTimeStampedTable, BaseDataSet

"""If a TimeSeries changes parameters along the way, it should be converted
into a TimeLapse measurement, which has the capability of attaching parameters
to a slice of measurements.
Another option is to change the TimeSeries definition to also be a sort of 
TimeLapse, where the slices corresponds to individual launches of the logger.
Even if the logger is relaunched with new measurement parameters, it could be
considered part of the same time series.
"""


#------------------------------------------------------------------------------
# PyDatastorage derived Table definitions
#------------------------------------------------------------------------------
        
class BaseMeasurementTable(BaseTimeStampedTable):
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
    _expectedrows = 1000000
    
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
                        CoordZ = Float64Col(pos=5, dflt=np.NaN),
                        SensorName = StringCol(32, pos=6, dflt=""))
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
        
            
    
class SensorPropertyTable(BaseTimeStampedTable):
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
    
    def set_import_complete(self, FileID, value):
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
        
        for row in self.node.where('FileID == {0}'.format(FileID)):
            row['ImportComplete'] = value
            row.update()
        self.node.flush()
    
    def is_import_complete(self, FileID=None, FileName=None):
        if FileID is not None:
            indices = self.group.DataFile.get_where_list('FileID=={0}'.format(FileID))
        elif FileName:
            # # Always use plain string in query, decode if bytes
            
            import re

            # pdb.set_trace()
            
            # if isinstance(FileName, bytes):
            #     clean_name = re.sub(r'[\x00-\x1F\x7F]', '', FileName.decode("utf-8"))
            # else:
            #     clean_name = re.sub(r'[\x00-\x1F\x7F]', '', FileName)
            # query = 'FileName=="{}"'.format(clean_name)
            # indices = self.group.DataFile.get_where_list(query)
                
            # Clean the filename
            if isinstance(FileName, bytes):
                clean_name = re.sub(r'[\x00-\x1F\x7F]', '', FileName.decode("utf-8"))
            else:
                clean_name = re.sub(r'[\x00-\x1F\x7F]', '', FileName)
            # Read all rows and search for a match
            all_files = self.group.DataFile.read()
            found = [i for i, row in enumerate(all_files) if row['FileName'].decode('utf-8') == clean_name]
            if not found:
                raise ValueError('File not found in DataFile table')
            index = found[0]
            return self.group.DataFile[index]['ImportComplete']
        else:
            raise ValueError('No file identifier passed.')
        
        if len(indices) == 0:
            raise ValueError('File not found in DataFile table')
            
        return self.group.DataFile[indices[0]]['ImportComplete']

        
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
        
        for n, t in list(self._tables.items()):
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
            
        2) Returns ParameterSetID
        """
        if isinstance(kwargs['Value'], str):
            return self.ParameterString.add(**kwargs)
        else:
            return self.ParameterValue.add(**kwargs)
    
    def get_ID_list(self):
        """Return sorted unique iterable of ParmeterSetIDs."""
        psids = []
        psids.extend(self.ParameterString.node.cols.ParameterSetID)
        psids.extend(self.ParameterString.node.cols.ParameterSetID)
        
        return np.unique(psids)
    
    def get(self, ParameterSetID, pname=None):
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
                if pname is not None and row['Name'] != pname:
                    # only include if it matches the specified name
                    continue
                fullrow = row.fetch_all_fields()
                r = dict(Name = fullrow['Name'],
                         Value = fullrow['Value'])
                result.append(r)
        #for row in self.ParameterValue.node.read_where(condition):
        for row in self.ParameterValue.node:
            if row['ParameterSetID'] == ParameterSetID:
                if pname is not None and row['Name'] != pname:
                    # only include if it matches the specified name
                    continue
                fullrow = row.fetch_all_fields()
                r = dict(Name = fullrow['Name'],
                         Value = fullrow['Value'],
                         DataTypeID = fullrow['DataTypeID'])
                result.append(r)
        return result
    
    def identical(self, ParameterSet, ParameterSetID):
        """Tests if the passed ParameterSet is identical to the one with the
        specified ParameterSetID.
        
        Parameters
        ----------
        ParameterSet : list of dicts or dict
            A list of dicts as returned by ParameterSetWrapper.get(), or a 
            dictionary with parameter names as keys and dictionaries with
            keys ['Value', 'DataType', 'DataTypeID'] as values (or just a string
            if the datatype is a string).
            
        ParameterSetID : int
            The ID of the ParameterSet to test against. Will be read from table.
        
        Returns
        -------
        result : boolean
            True if the two are identical, otherwise False.
            
        Notes
        -----
        DataTypeID is compared if present in the passed ParameterSet, and
        ignored if it is not present.
        """
        
        def _getkey(item):
            return item['Name']
        
        # get and sort list of parameters from table
        PS1 = sorted(self.get(ParameterSetID), key=_getkey)
        
        # if the two do not have same number of parameters they are not identical
        if len(PS1) != len(ParameterSet):
            return False
        
        try:
            # if it is a list of dicts, just sort it...
            PS2 = sorted(ParameterSet, key=_getkey)
        except:
            # if it is a dict of dicts, convert to a sorted list of dicts
            PS2 = []
            for name in sorted(ParameterSet.keys()):
                PS2.append(dict(Name=name).update(ParameterSet[name]))
        
        # now compare
        for ix in range(len(PS1)):
            if PS1[ix]['Name'] != PS2[ix]['Name']:
                # Parameter Names do not match
                return False
            if PS1[ix]['Value'] != PS2[ix]['Value']:
                # Parameter Values do not match
                return False                
            if 'DataTypeID' in list(PS2[ix].keys()):
                if PS1[ix]['Value'] != PS2[ix]['Value']:
                    # Parameter DataTypeID specified and do not match
                    return False                
        
        # The two parameter sets are identical (possibly not comparing DataTypeID)
        return True
        
    def find(self, ParameterSet, index_list=list(range(-1,-6,-1))):
        """Find the ParameterSetID of the passed ParameterSet, if it already
        exists in the parameter set tables. Possibly search only the 
        ParameterSets specified in index_list.
        
        Parameters
        ----------
        ParameterSet :
        
        index_list : list of ints or None
            List of indexes of ParameterSets to search. The indices are 
            considered indices in to a list of ParametereSetIDs as returned
            by ParameterSetWrapper.get_ID_list(). Indices may be negative, 
            counting from the end of the ParameterSetID list.
            The default is range(-1,-6,-1) meaning to search the 5 latest added
            ParameterSets (the parameter sets with the 5 highest ParameterSetIDs.
            If None, all ParameterSets will be searched, from highest to lowest
            ParameterSetID.
            
        Returns
        -------
        result : int or None
            Returns the ParameterSetID of the first matching ParameterSet in
            the order specified in index_list. Or None, if no match is found.
        
        Notes
        -----
        
        """
        
        psids = self.get_ID_list()
        
        if index_list is None:
            index_list = reversed(list(range(len(psids))))
        
        nids = len(psids)
        
        use_ids = []
        for id in index_list:
            try:
                use_ids.append(psids[id])
            except:
                pass
        
        for psid in use_ids:
            if self.identical(ParameterSet, psid):
                return psid
        
        return None
        
        
#------------------------------------------------------------------------------
# TimeSeriesDataSet definition
#------------------------------------------------------------------------------

class TimeSeriesDataSet(BaseDataSet):
    """Defines and creates/opens a TimeSeriesDataSet."""
    _tables = dict(Measurement = SeriesMeasurementTable, 
                   Sensor = SensorEntityTable, 
                   SensorProperty = SensorPropertyTable,
                   ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable,
                   ParameterSet = ParameterSetWrapper,
                   DataFile = DataFileTable)
