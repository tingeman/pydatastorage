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
 (1,  u'SP',         u'SP',             u'V',         u'SP'),
 (2,  u'rho_app',    u'\\rho_a',        u'\\Omega m', u'Apparent Resistivity value'),
 (3,  u'IP',         u'IP',             u'mV/V',      u'One IP window'),
 (4,  u'SNR',        u'SNR',            u'dB',        u'Signal to noise ratio'),
 (5,  u'R',          u'R',              u'\\Omega',   u'Resistance'),
 (6,  u'I',          u'I',              u'A',         u'Current'),
 (7,  u'delta_U',    u'\\deltaU',       u'V',         u'Voltage difference'),
 (8,  u'm',          u'm',              u'ms',        u'Chargeability'),
 (9,  u'IP_delta_U', u'IP\\deltaU',     u'V',         u'IPDeltaVoltage'),
 (10, u'Temp',       u'T',              u'C',         u'Temperature'),
 (11, u'eps_r',      u'\\varepsilon_r', u'',          u'Relative Permittivity'),
 (12, u'Time',       u't',              u's',         u'Time'),
 (13, u'Stacks',     u'n',              u'',          u'Number of repetitions averaged'),
 (14, u'Distance',   u'd',              u'm',         u'Distance measurement'),
 (15, u'Depth',      u'd',              u'm',         u'Depth measurement'),
 (16, u'EC',         u'EC',             u'S/m',       u'Electrical conductivity'),
 (17, u'ALT',        u'ALT',            u'm',         u'Active Layer Thickness'),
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
            for i in xrange(len(data_types)):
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




