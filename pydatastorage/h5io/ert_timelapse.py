from tables import *
try:
    import ipdb as pdb
except:
    import pdb

from .bases import BaseTable, BaseTimeStampedTable
from .timelapse import TimeLapseDataSet
from .timelapse import TimeSliceTable, \
                       SensorEntityTable, SensorPropertyTable, \
                       ParameterValueTable, ParameterStringTable, \
                       ParameterSetWrapper, DataFileTable

from .timeseries import  BaseMeasurementTable

                       
#------------------------------------------------------------------------------
# PyDatastorage derived Table definitions
#------------------------------------------------------------------------------

class QuadrupoleEntityTable(BaseTable):
    _name = 'Quadrupole'
    _title = "Holds electrode ABMN combinations. "
    _description = dict(QuadrupoleID = Int32Col(pos=0, dflt=-1),
                        QuadrupoleKey = StringCol(43, pos=1, dflt='0;0;0;0'),
                        A_ID = Int32Col(pos=2, dflt=0),
                        B_ID = Int32Col(pos=3, dflt=0),
                        M_ID = Int32Col(pos=4, dflt=0),
                        N_ID = Int32Col(pos=5, dflt=0))
    _add_returns = 'QuadrupoleID'
    
    def add(self, **kwargs):
        """Add (append) a quadrupole to the data set. A quadrupole represents 
        four electrodes for a DC resistivity or IP measurement. A and B are
        current electrodes, M and N are potential electrodes.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.

        QuadrupoleID : int
            The ID of the quadrupole. If QuadrupoleID is not passed or is None, 
            the next available QuadrupoleID (max column + 1) will be used - or
            if the quadrupole already exists, the existing ID will be returned.
            If QuadrupoleID is specified and does not match the ID of any 
            existing and identical quadrupole, an exception is raised.
            
        QuadrupoleKey : string
            A string representation of the quadrupole, consisting of the four
            electrode ids (SensorIDs) joined by ';': e.g. '1;2;3;4' where
            A_ID=1, B_ID=2, M_ID=3, N_ID=4.
        
         A_ID, B_ID, M_ID, N_ID: int 
            The SensorIDs of the individual A,B,M,N electrodes.
            
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            Unless the quadrupole exists, in which case an exception is raised.
            
        2) Otherwise the QudrupoleID of the added (or existing) row is returned.
        """
        
        # Make sure we have a QuadrupoleKey
        kwargs['QuadrupoleKey'] = self._get_quadrupolekey(**kwargs)
        if not 'QuadrupoleKey' in kwargs or kwargs['QuadrupoleKey'] is None:
            err_str = 'QuadrupoleKey or A,B,M,N ids are required.'
            raise ValueError(err_str)
        
        # If QuadrupoleKey already exists in table, return the corresponding
        # ID, unless other return value is specified in class definition.
        qid = self.get_quadrupoleid(QuadrupoleKey=kwargs['QuadrupoleKey'])
        
        if qid is not None:
            # The quadrupole already exists
            if ('QuadrupoleID' in kwargs and 
                kwargs['QuadrupoleID'] is not None and
                kwargs['QuadrupoleID'] != qid):
                # QuadrupoleID does not match the one in the table
                err_str = 'The specified QuadrupoleID does not match the ID of '
                err_str = err_str + 'the existing entry with same QuadrupoleKey'
                err_str = err_str + ' ({0}).'
                err_str = err_str.format(kwargs['QuadrupoleKey'])
                raise ValueError(err_str)
            
            # if the caller wants a row returned, raise exception
            if 'append' in kwargs and kwargs['append'] == False:
                err_str = 'Quadrupole exists and no row will be added, thus'
                err_str = err_str + 'a row cannot be returned.'
                raise ValueError(err_str)
            
            # return the ID or raise exception
            if self._add_returns == 'QuadrupoleID':
                return qid
            else:
                err_str = 'Quadrupole with Quadrupolekey ({0}) already exists.'
                err_str = err_str.format(kwargs['QuadrupoleKey'])
                raise ValueError(err_str)            
        
        #ix = self.node.getWhereList('QuadrupoleKey == "{0}"'.format(
        #                            kwargs['QuadrupoleKey']))
        #if len(ix) > 0:
        #    # The quadrupole already exists
        #    if ('QuadrupoleID' in kwargs and 
        #        kwargs['QuadrupoleID'] is not None and
        #        kwargs['QuadrupoleID'] != self.node[ix[0]]['QuadrupoleID']):
        #        # QuadrupoleID does not match the one in the table
        #        err_str = 'The specified QuadrupoleID does not match the ID of '
        #        err_str = err_str + 'the existing entry with same QuadrupoleKey'
        #        err_str = err_str + ' ({0}).'
        #        err_str = err_str.format(kwargs['QuadrupoleKey'])
        #        raise ValueError(err_str)
        #    
        #    # if the caller wants a row returned, raise exception
        #    if 'append' in kwargs and kwargs['append'] == False:
        #        err_str = 'Quadrupole exists and no row will be added, thus'
        #        err_str = err_str + 'a row cannot be returned.'
        #        raise ValueError(err_str)
        #    
        #    # return the ID or raise exception
        #    if self._add_returns == 'QuadrupoleID':
        #        return self.node[ix[0]]['QuadrupoleID'])
        #    else:
        #        err_str = 'Quadrupole with Quadrupolekey ({0}) already exists.'
        #        err_str = err_str.format(kwargs['QuadrupoleKey'])
        #        raise ValueError(err_str)
            
        
        # Make sure we have the individual electrode IDs
        if ('A_ID' not in kwargs or
            'B_ID' not in kwargs or
            'M_ID' not in kwargs or
            'N_ID' not in kwargs):
            ids = self._get_ABMN_ids(**kwargs)
            kwargs.update(ids)
        
        # Do the electrodes (sensors) exist?
        if not self._quadrupole_electrodes_exist(**kwargs):
            err_str = 'At least one of the specified electrodes do not exist '
            err_str = err_str + 'in the sensor table '
            err_str = err_str + '({0}).'.format(kwargs['QuadrupoleKey'])
            raise ValueError(err_str)

        # Calculate QuadrupoleID if it is not passed, 
        # otherwise check existence
        if not 'QuadrupoleID' in kwargs or kwargs['QuadrupoleID'] is None:
            kwargs['QuadrupoleID'] = self.get_next_id('QuadrupoleID')
        elif self.exists('QuadrupoleID', kwargs['QuadrupoleID']):
            err_str = 'Quadrupole with QuadrupoleID {0} already exists.'
            err_str = err_str.format(kwargs['QuadrupoleID'])
            raise ValueError(err_str)
            
        return super(QuadrupoleEntityTable, self).add(**kwargs)
    
    def _quadrupole_electrodes_exist(self, **kwargs):
        """Check if electrodes exist in the Sensor table"""
        ids = ['A_ID','B_ID','M_ID','N_ID']
        if ('A_ID' not in kwargs or
            'B_ID' not in kwargs or
            'M_ID' not in kwargs or
            'N_ID' not in kwargs):
            # Parse the QuadrupoleKey and add electrode ids to kwargs
            elist = self._get_ABMN_ids(QuadrupoleKey=kwargs['QuadrupoleKey'])
            kwargs.update(list(zip(ids,elist)))
        
        for id in ids:
            # iterate through A,B,M,N IDs 
            if not self.exists('SensorID', kwargs[id], table=self.group.Sensor):
                # fail if the SensorID does not exist in the Sensor table
                return False
        
        # If all exist, return True
        return True
    
    def get_quadrupoleid(self, **kwargs):
        """Return the QuadrupoleID of quadrupole with QuadrupoleKey. Return
        None if it does not exist.
        """
        ix = self.node.get_where_list('QuadrupoleKey == "{0}"'.format(
                                    kwargs['QuadrupoleKey']))
        if len(ix) > 0:
            return self.node[ix[0]]['QuadrupoleID']
        else:
            return None
        
    def _get_quadrupolekey(self, **kwargs):
        """Return the QuadrupoleKey, either from kwargs if it is given, or
        by joining idividual A,B,M,B IDs.
        """
        if not 'QuadrupoleKey' in kwargs or kwargs['QuadrupoleKey'] is None:
            if ('A_ID' not in kwargs or
                'B_ID' not in kwargs or
                'M_ID' not in kwargs or
                'N_ID' not in kwargs):
                raise ValueError('Either QuadrupoleKey or A_ID, B_ID, M_ID and '
                                 'N_ID must be specified.')
            else:
                return '{0:d};{1:d};{2:d};{3:d}'.format(kwargs['A_ID'], 
                                                        kwargs['B_ID'], 
                                                        kwargs['M_ID'], 
                                                        kwargs['N_ID'])
        
        try:
            self._get_ABMN_ids(**kwargs)
        except ValueError:
            err_str = 'Invalid QuadrupoleKey passed {0}.'
            err_str = err_str.format(kwargs['QuadrupoleKey'])
            raise ValueError(err_str)
        
        return kwargs['QuadrupoleKey']
    
    def _get_ABMN_ids(self, **kwargs):
        """Return dictionary with A_ID, B_ID, M_ID, N_ID as key/value pairs by 
        splitting the QuadrupoleKey keyword argument. If the IDs are also given
        in as keyword arguments, they will be checked against the ones split
        from QuadrupoleKey.
        """
        ids = ['A_ID','B_ID','M_ID','N_ID']
        if 'QuadrupoleKey' in kwargs and kwargs['QuadrupoleKey'] is not None:
            # parse individual electrode ids
            A_ID, B_ID, M_ID, N_ID = list(map(int, 
                                         kwargs['QuadrupoleKey'].split(';')))
        else:
            raise ValueError('Invalid QuadrupoleKey passed.')
        
        if (('A_ID' in kwargs and kwargs['A_ID'] != A_ID) or
            ('B_ID' in kwargs and kwargs['B_ID'] != B_ID) or
            ('M_ID' in kwargs and kwargs['M_ID'] != M_ID) or
            ('N_ID' in kwargs and kwargs['N_ID'] != N_ID)):
            raise ValueError('QuadrupoleKey is not consistent with the '
                             'specified A,B,M,N electrode IDs.')
            
        return dict(list(zip(ids, [A_ID, B_ID, M_ID, N_ID])))
                

class ERTSliceMeasurementTable(BaseMeasurementTable):
    _name = 'Measurement'
    _title = 'Holds actual ERT measurements'
    _description = dict(QuadrupoleID = Int32Col(pos=7, dflt=0),
                        SliceID = Int64Col(pos=8, dflt=0))
    _add_returns = 'MeasureID'
    _expectedrows = 1000000
    #_indices = ['MeasureID']  # Not possible to index UInt64Col!
    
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

        QuadrupoleID : int   
            The ID of the quadrupole used to collect the measurement to be 
            added. If the QuadrupoleID is not registered in the Quadrupole 
            Table, an exception will be raised. Either the QuadrupoleID or the 
            QuadrupoelKey must be specified.
        
        QuadrupoleKey : int   
            A string of SensorIDs joined by ';' describing uniquely the 
            quadrupole used to collect the measurement (e.g. '0;1;2;3' in the
            order A;B;M;N). The quadrupole must already be registered in the 
            Quadrupole Table. Either the QuadrupoleID or the QuadrupoelKey must 
            be specified.
        
        SliceID : int   (default 0)
            The ID of the time slice the measurement belongs to.
            The SliceID is defaults to 0 if not specified, and a corresponding
            entry must be available in the TimeSlice table.
        
        TimeStamp : int  (required)
            An integer representing the time of the measurement as the number 
            of timeunits from the timeepoch.
        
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
        
        # If QuadrupoleKey is specified, add the quadrupole to the 
        # quadrupole table and get the ID (get the ID of existing 
        # quadrupole if possible.
        
        if 'QuadrupoleKey' in kwargs and kwargs['QuadrupoleKey'] is not None:
            qpkey = kwargs.pop('QuadrupoleKey')
            kwargs['QuadrupoleID'] = \
                    self.parent.Quadrupole.get_quadrupoleid(QuadrupoleKey=qpkey)
        
        # Check for quadrupole with QuadrupoleID
        if not 'QuadrupoleID' in kwargs or kwargs['QuadrupoleID'] is None:
            raise ValueError('Required keyword argument "QuadrupoleID" must be '
                                'included in the call to Measurement.add!')
        
        elif not self.exists('QuadrupoleID', kwargs['QuadrupoleID'], 
                             table=self.group.Quadrupole):
            err_str = 'Quadrupole with QuadrupoleID {0} does not exist.'
            err_str = err_str.format(kwargs['QuadrupoleID'])
            raise ValueError(err_str)
        
        return super(ERTSliceMeasurementTable, self).add(**kwargs)

                       
#------------------------------------------------------------------------------
# DataSet definition
#------------------------------------------------------------------------------

class ERTTimeLapseDataSet(TimeLapseDataSet):
    """Defines and creates/opens a ERTTimeLapseDataSet."""
    _tables = dict(TimeSlice = TimeSliceTable,
                   Measurement = ERTSliceMeasurementTable, 
                   Sensor = SensorEntityTable, 
                   SensorProperty = SensorPropertyTable,
                   Quadrupole = QuadrupoleEntityTable,
                   ParameterValue = ParameterValueTable, 
                   ParameterString = ParameterStringTable,
                   ParameterSet = ParameterSetWrapper,
                   DataFile = DataFileTable)

    
    def remove_file(self, filename):
        rows = self.DataFile.node.read_where('FileName == "{0}"'.format(filename))
        if len(rows) == 0:
            raise ValueError('File not registered! {0}'.format(filename))
        #elif len(file_id) > 1:
        #    pdb.set_trace()
        #    raise ValueError('Multiple ids associate with same filename! {0}'.format(set(file_id)))

        file_ids = set(rows['FileID'])
        
        #pdb.set_trace()
        
        for fid in file_ids:
            slices = self.TimeSlice.node.read_where('FileID == {0}'.format(fid))
            if len(slices) > 0:
                slice_ids = set(slices['SliceID'])
                parameterset_ids = set(slices['ParameterSetID'])
                
                # handle parametersets if any
                for psid in parameterset_ids:
                    # is parameterset used in other slices not originating from this file?
                    psid_slices = self.TimeSlice.node.read_where('ParameterSetID == {0}'.format(psid))
                    if len(set(psid_slices['FileID'])) == 1:
                        # no slices from other files refer to this parameterset
                        # it is safe to remove it
                        self.remove_parameterset(psid)

                for sid in slice_ids:
                    self.remove_sensor_properties(sid)
                    self.remove_measurements(sid)
                    self.remove_timeslice(sid)
                
            myrowids = [r.nrow for r in self.DataFile.node.iterrows() if r['FileID'] == fid]            
            if len(myrowids) == 1:
                self.DataFile.node.remove_row(myrowids[0])
            if len(myrowids) > 1:
                self.DataFile.node.remove_rows(myrowids[0], myrowids[-1]+1)
                    
    def remove_timeslice(self, slice_id):
        if len(self.TimeSlice.node) > 0:
            myrowids = [r.nrow for r in self.TimeSlice.node.iterrows() if r['SliceID'] == slice_id]            
            if len(myrowids) == 1:
                self.TimeSlice.node.remove_row(myrowids[0])
            elif len(myrowids) > 1:
                self.TimeSlice.node.remove_rows(myrowids[0], myrowids[-1]+1)            
            
    def remove_parameterset(self, ps_id):
        if len(self.ParameterString.node) > 0:
            myrowids = [r.nrow for r in self.ParameterString.node.iterrows() if r['ParameterSetID'] == ps_id]
            if len(myrowids) == 1:
                self.ParameterString.node.remove_row(myrowids[0])
            elif len(myrowids) > 1:
                self.ParameterString.node.remove_rows(myrowids[0], myrowids[-1]+1)
        if len(self.ParameterValue.node) > 0:
            myrowids = [r.nrow for r in self.ParameterValue.node.iterrows() if r['ParameterSetID'] == ps_id]
            if len(myrowids) == 1:
                self.ParameterValue.node.remove_row(myrowids[0])
            elif len(myrowids) > 1:
                self.ParameterValue.node.remove_rows(myrowids[0], myrowids[-1]+1)        
        
    def remove_sensor_properties(self, slice_id):
        if len(self.SensorProperty.node) > 0:
            myrowids = [r.nrow for r in self.SensorProperty.node.iterrows() if r['SliceID'] == slice_id]
            if len(myrowids) == 1:
                self.SensorProperty.node.remove_row(myrowids[0])
            elif len(myrowids) > 1:
                self.SensorProperty.node.remove_rows(myrowids[0], myrowids[-1]+1)        

    def remove_measurements(self, slice_id):
        if len(self.Measurement.node) > 0:
            myrowids = [r.nrow for r in self.Measurement.node.iterrows() if r['SliceID'] == slice_id]
            if len(myrowids) == 1:
                self.Measurement.node.remove_row(myrowids[0])
            elif len(myrowids) > 1:
                self.Measurement.node.remove_rows(myrowids[0], myrowids[-1]+1)        
        
    
    def _pass(self):
        pass

#

       
