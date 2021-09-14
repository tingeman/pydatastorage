from tables import *
import numpy as np
import re
import os.path
import datetime as dt
from matplotlib.dates import num2date, drange
import sqlite3

import pdb


"""
There are some deficiencies in the Matlab reading of pytables hdf5 files
See discussion and alternative m-file implementations in:

http://osdir.com/ml/python.pytables.user/2006-03/msg00052.html
http://webcache.googleusercontent.com/search?q=cache:http://wiki.scipy.org/Cookbook/hdf5_in_Matlab
https://groups.google.com/forum/#!topic/pydata/_DcLruAqh6k

"""

class DataType(IsDescription):
    DataTypeID = UInt16Col(pos=0)
    Name = StringCol(32, pos=1)
    Symbol = StringCol(32, pos=2)
    Unit = StringCol(32, pos=3)
    Explanation = StringCol(32, pos=4)    
    
    
data_types = [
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
]


class H5DataFile(object):
    def __init__(self, filename, title="Data Storage File", mode='a'):
        self.filename = filename
        self.mode = mode
        self.filehandle = None
        self.title = title
        
        if os.path.exists(filename):
            #raise IOError('File already exists, opening existing file not yet implemented')
            self.open()
        else:
            self.create()
            self.open()
        
    def create(self):
        """Initialize the data storage file, setting up the different directories
        and tables.

        This should probably eventually be split in several functions.
        """
        with openFile(self.filename, mode=self.mode, title=self.title) as h5file:
            # Create a new group under "/" (root)
            h5file.createGroup("/", 'DataSets',
                           'Individual data sets')
            h5file.createGroup("/", 'DerivedData',
                           'Data sets derived by combining sets from '
                           'the group DataSets')

            h5file.createGroup("/", 'Station_info',
                           'Information about the measurement station')

            h5file.createTable("/", 'DataType', DataType,
                           "Data types and their units")

            # Fill the DataType table
            datatype = h5file.root.DataType.row
            for i in range(len(data_types)):
                datatype['DataTypeID'] = data_types[i][0]
                datatype['Name'] = data_types[i][1]
                datatype['Symbol'] = data_types[i][2]
                datatype['Unit'] = data_types[i][3]
                datatype['Explanation'] = data_types[i][4]
                # Insert a new datatype record
                datatype.append()
                
            h5file.root.DataType.flush()
    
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
        
        if self.filehandle is not None:
            if self.filehandle.isopen:
                if self.filehandle.mode == mode:
                    # Is the file opened in the correct mode, then return handle
                    return self.filehandle
                else:
                    # ... otherwise close it and open correctly
                    self.filehandle.close()
        
        self.filehandle = openFile(self.filename, mode=self.mode, title=self.title)
        self.title = self.filehandle.title
        return self.filehandle
        
    def close(self):
        try:
            self.filehandle.close()
        except:
            pass




