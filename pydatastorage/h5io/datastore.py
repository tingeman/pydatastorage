from tables import *
import numpy as np
import re
import os.path
import datetime as dt
from matplotlib.dates import num2date, drange
import sqlite3

import pdb

from .bases import BaseGroup, BaseTable

#------------------------------------------------------------------------------
# Table and group class definitions
#------------------------------------------------------------------------------

class DataSetsGroup(BaseGroup):
    _type = 'DataGroup'
    _name = 'DataSets'
    _title = 'Individual data sets'
    pass

class DerivedDataGroup(BaseGroup):
    _type = 'DataGroup'
    _name = 'DerivedData'
    _title = 'Data sets derived by combining sets from the group DataSets'
    pass

class StationInfoGroup(BaseGroup):
    _type = 'InfoGroup'
    _name = 'StationInfo'
    _title = 'Information about the measurement station'
    pass

class DataTypeTable(BaseTable):
    _name = 'DataType'
    _description = dict(DataTypeID = UInt16Col(pos=0),
                        Name = StringCol(32, pos=1),
                        Symbol = StringCol(32, pos=2),
                        Unit = StringCol(32, pos=3),
                        Explanation = StringCol(32, pos=4))
    
    _fixture = [
        #ID, Name,          Symbol,            Unit,         Description
        (0,  'Value',      'VAL',            '',          'Unspecified value'),
        (1,  'SP',         'SP',             'V',         'SP'),
        (2,  'rho_app',    '\\rho_a',        '\\Omega m', 'Apparent Resistivity value'),
        (3,  'IP',         'IP',             'mV/V',      'One IP window'),
        (4,  'SNR',        'SNR',            'dB',        'Signal to noise ratio'),
        (5,  'R',          'R',              '\\Omega',   'Resistance'),
        (6,  'I',          'I',              'A',         'Current'),
        (7,  'delta_U',    '\\deltaU',       'V',         'Voltage difference'),
        (8,  'm',          'm',              'ms',        'Chargeability'),
        (9,  'IP_delta_U', 'IP\\deltaU',     'V',         'IPDeltaVoltage'),
        (10, 'Temp',       'T',              'C',         'Temperature'),
        (11, 'eps_r',      '\\varepsilon_r', '',          'Relative Permittivity'),
        (12, 'Time',       't',              's',         'Time'),
        (13, 'Stacks',     'n',              '',          'Number of repetitions averaged'),
        (14, 'Distance',   'd',              'm',         'Distance measurement'),
        (15, 'Depth',      'd',              'm',         'Depth measurement'),
        (16, 'EC',         'EC',             'S/m',       'Electrical conductivity'),
        (17, 'ALT',        'ALT',            'm',         'Active Layer Thickness'),
        (18, 'pct',        '%',              '%',         'Percentage')]

        
#------------------------------------------------------------------------------
# Function to be bound to several classes
#------------------------------------------------------------------------------

def _get_datatypeid(h5file, **kwargs):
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
            if kwargs[c] != "":
                # A bug in numexpr (which propagates into pytables) means
                # that we cannot compare to an empty string!
                conditions.append('({0}=="{1}")'.format(c, kwargs[c]))
    
    if not conditions:
        raise ValueError('Unknown keyword arguments passed!')
        
    cond = ' & '.join(conditions)
    
    # Now perform the lookup
    rows = h5file.root.DataType.read_where(cond)
    
    # Raise errors if no or too many rows are returned (there should not be
    # more than one)
    if len(rows) == 0:
        raise ValueError('DataType with {0} does not exist.'.format(cond))
    else:
        # Here we should implement our own testing of empty strings
        # so that if any of the kwargs contain empty strings
        # any rows where these fields are not empty are deleted from the
        # result.
        pass
    
    if len(rows) > 1:
        raise ValueError('Several DataTypes match {0}.'.format(cond))
    
    return rows['DataTypeID'][0]
        
#------------------------------------------------------------------------------
# DataStore class definitions
#------------------------------------------------------------------------------

class DataStore(BaseGroup):
    _type = 'DataStore'
    _nodes = dict(DataSets = DataSetsGroup,
                  DerivedData = DerivedDataGroup,
                  StationInfo = StationInfoGroup,
                  DataType = DataTypeTable)
    _title = "Defines the basic file storage."

    
    def __init__(self, filename, title="Data Storage File", mode='a'):
        self.filename = filename
        self.mode = mode
        self.h5file = None
        self.root = None
        self._title = title

        self._name = None # None necessary for root group
        self.path = None # None necessary for root group 
        
        if os.path.exists(filename):
            #raise IOError('File already exists, opening existing file not yet implemented')
            self.open()
        else:
            self.create()
        
        super(DataStore, self).__init__(h5file=self.h5file, 
                                        group=self.group, 
                                        name=None)
        
    def create(self):
        """Initialize the data storage file, setting up the different directories
        and tables.

        This should probably eventually be split in several functions.
        """

        self.open()
        self.group._v_attrs.type = self._type
    
    def __enter__(self):
        return self.open()
    
    def __exit__(self, type, value, traceback):
        self.close()

    def __del__(self):
        self.close()
        
    def open(self, mode=None):
        if mode is None:
            mode = self.mode
        else:
            self.mode = mode
        
        if self.h5file is not None:
            if self.h5file.isopen:
                if self.h5file.mode == mode:
                    # Is the file opened in the correct mode, then return handle
                    return self
                else:
                    # ... otherwise close it and open correctly
                    self.h5file.close()
        
        if os.path.exists(self.filename) and self.mode=='a':
            self.h5file = open_file(self.filename, mode=self.mode)
        else:
            self.h5file = open_file(self.filename,
                                   mode=self.mode, 
                                   title=self._title)
            
        self.root = self.h5file.root
        self.group = self.root
        self._title = self.h5file.title
        return self
        
    def close(self):
        try:
            self.h5file.close()
        except:
            pass
    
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
        return _get_datatypeid(self.h5file, **kwargs)



