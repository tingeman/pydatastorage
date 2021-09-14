from tables import *
import pdb

from .bases import BaseTable, BaseTimeStampedTable
from .timeseries import TimeSeriesDataSet
from .timeseries import SeriesMeasurementTable, SensorEntityTable, \
                       ParameterValueTable, ParameterStringTable, \
                       ParameterSetWrapper, DataFileTable
from .timeseries import SensorPropertyTable as SeriesSensorPropertyTable


#------------------------------------------------------------------------------
# PyDatastorage derived Table definitions
#------------------------------------------------------------------------------

class TimeSliceTable(BaseTimeStampedTable):
    _name = 'TimeSlice'
    _title = "Defines time slices of the time lapse series. "
    _description = dict(SliceID = Int64Col(pos=0, dflt=0),
                        TimeStamp = Int64Col(pos=1),
                        ParameterSetID = Int64Col(pos=2, dflt=-1),
                        FileID = Int64Col(pos=2, dflt=-1))
    _add_returns = 'SliceID'
    
    def add(self, **kwargs):
        """Add (append) a time slice to the data set. A time slice represents a
        group of measurements that can be considered aproximately coincident in
        time, or at least grouped in time, e.g. a series of measurement 
        collected every 6 hours, or once a day, or once a year. There can be one
        parameter set related to each time slice, which could be used to store
        the measurement settings, if these vary over time (number of stacks, 
        injected current, excitation time etc.)
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        SliceID : int
            The ID of the time slice. If SliceID is not passed or is None, the 
            next available SliceID (max column + 1) will be used.
            
        TimeStamp : int  (required)
            An integer representing the number of timeunits from the timeepoch.
        
        ParameterSetID : int (default -1)
            The ID of the ParameterSet describing the time slice measurements.
            Defaults to -1, meaning no parameters for this time slice.
        
        FileID : int (default -1)
            The ID of the file in the DataFile table, from which the slice
            originated. Defaults to -1, which is no file
            
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) Otherwise the SliceID of the added row is returned
        """
        
        # Check that TimeStamp is given
        if not 'TimeStamp' in kwargs:
            raise TypeError('Required keyword argument "TimeStamp" must be '
                            'included in the call to SensorProperty.add!')
        elif kwargs['TimeStamp'] is None:
            raise ValueError('Required keyword argument "TimeStamp" must '
                             'have integer value in the call to '
                             'SensorProperty.add!')
        
        # check that SliceID is given
        if not 'SliceID' in kwargs or kwargs['SliceID'] is None:
            kwargs['SliceID'] = self.get_next_id('SliceID')
        elif self.exists('SliceID', kwargs['SliceID']):
            err_str = 'TimeSlice with SliceID {0} already exists.'
            err_str = err_str.format(kwargs['SliceID'])
            raise ValueError(err_str)
        
        # Check for parameter set with ParameterSetID
        if not 'ParameterSetID' in kwargs or kwargs['ParameterSetID'] is None:
            kwargs['ParameterSetID'] = -1
        elif (kwargs['ParameterSetID'] != -1
                and not self.exists('ParameterSetID', kwargs['ParameterSetID'], 
                                table=self.group.ParameterValue)
                and not self.exists('ParameterSetID', kwargs['ParameterSetID'], 
                                table=self.group.ParameterString)):
            err_str = 'ParameterSet with ParameterSetID {0} does not exist.'
            err_str = err_str.format(kwargs['ParameterSetID'])
            raise ValueError(err_str)

        # Check for datafile with FileID
        if not 'FileID' in kwargs or kwargs['FileID'] is None:
            kwargs['FileID'] = -1
        elif (kwargs['FileID'] != -1
                and not self.exists('FileID', kwargs['FileID'], 
                                table=self.group.DataFile)):
            err_str = 'DataFile with FileID {0} does not exist in DataFile table.'
            err_str = err_str.format(kwargs['FileID'])
            raise ValueError(err_str)
            
        return super(TimeSliceTable, self).add(**kwargs)


class SliceMeasurementTable(SeriesMeasurementTable):
    _name = 'Measurement'
    _title = 'Holds actual measurements'
    _description = dict(SliceID = Int64Col(pos=8, dflt=0))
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
        
        SliceID : int   (default 0)
            The ID of the time slice the measurement belongs to.
            The SliceID is defaults to 0 if not specified, and a corresponding
            entry must be available in the TimeSlice table.
        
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
            
        2) Otherwise returns the MeasureID.
        """
        
        # Check for time slice with SliceID
        if not 'SliceID' in kwargs or kwargs['SliceID'] is None:
            kwargs['SliceID'] = 0
        
        if not self.exists('SliceID', kwargs['SliceID'], 
                             table=self.group.TimeSlice):
            err_str = 'TimeSlice with SliceID {0} does not exist.'
            err_str = err_str.format(kwargs['SliceID'])
            raise ValueError(err_str)
        
        return super(SliceMeasurementTable, self).add(**kwargs)

        
class SensorPropertyTable(SeriesSensorPropertyTable):
    _name = 'SensorProperty'
    _title = "Properties of individual sensors, e.g. " + \
             "calibration values or contact resistances"
    _description = dict(SliceID = Int64Col(pos=7, dflt=-1))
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

        SliceID : int   (default -1)
            The ID of the time slice during which the property was measured.
            The SliceID defaults to -1 (no slice) if not specified. If a 
            SliceID >= 0 is specified, a corresponding entry must be available 
            in the TimeSlice table.        
        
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
            
        2) Otherwise the SensorID is returned.
        """
         
        # Check for time slice with SliceID
        if not 'SliceID' in kwargs or kwargs['SliceID'] is None:
            kwargs['SliceID'] = -1
        elif (kwargs['SliceID'] != -1 and
                not self.exists('SliceID', kwargs['SliceID'], 
                                table=self.group.TimeSlice)):
            err_str = 'TimeSlice with SliceID {0} does not exist.'
            err_str = err_str.format(kwargs['SliceID'])
            raise ValueError(err_str)
            
        return super(SensorPropertyTable, self).add(**kwargs)

#------------------------------------------------------------------------------
# DataSet definition
#------------------------------------------------------------------------------

class TimeLapseDataSet(TimeSeriesDataSet):
    """Defines and creates/opens a TimeLapseDataSet."""
    _tables = dict(TimeSlice = TimeSliceTable,
                   Measurement = SliceMeasurementTable, 
                   Sensor = SensorEntityTable, 
                   SensorProperty = SensorPropertyTable,
                   ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable,
                   ParameterSet = ParameterSetWrapper,
                   DataFile = DataFileTable)