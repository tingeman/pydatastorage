from tables import *
import numpy as np
import re
import os.path
import datetime as dt
from matplotlib.dates import num2date, drange

import pdb

from TimeSeriesGroup import BaseSeriesMeasurement
from TimeLapseGroup import Slice, SensorEntity, \
                           ParameterValue, ParameterString,       \
                           SensorProperty
from TimeLapseGroup import H5TimeLapseGroup

"""
There are some deficiencies in the Matlab reading of pytables hdf5 files
See discussion and alternative m-file implementations in:

http://osdir.com/ml/python.pytables.user/2006-03/msg00052.html
http://webcache.googleusercontent.com/search?q=cache:http://wiki.scipy.org/Cookbook/hdf5_in_Matlab
https://groups.google.com/forum/#!topic/pydata/_DcLruAqh6k

"""


class ERTSliceMeasurement(BaseSeriesMeasurement):
    QuadrupoleID = Int32Col(pos=7, dflt=-1)
    SliceID = Int64Col(pos=8, dflt=0)
    

class QuadrupoleEntity(IsDescription):
    QuadrupoleID = Int32Col(pos=0, dflt=-1)
    QuadrupoleKey = StringCol(43, pos=1, dflt='0;0;0;0')
    A_ID = Int32Col(pos=2, dflt=0)
    B_ID = Int32Col(pos=3, dflt=0)
    M_ID = Int32Col(pos=4, dflt=0)
    N_ID = Int32Col(pos=5, dflt=0)

    
class H5ERTTimeLapseGroup(H5TimeLapseGroup):
    type = 'ERTTimeLapse'
        
    def create(self):
        """Create a group based on the path stored in in self.path
        
        """
        
        try:
            super(H5ERTTimeLapseGroup, self).create()
        except:
            pass
        
        try:
            measures_table = self.h5file.getNode('/'.join([self.path,'Measurement']))
        except:
            measures_table = None
        
        if measures_table is not None:
            if len(measures_table) > 0:
                raise ValueError('There are measurements in SliceMeasurement '
                                 'table... nothing removed!')
            else:
                measures_table.remove()
        
        self.h5file.createTable(self.group, 'Measurement', ERTSliceMeasurement,
                                       'Holds actual ERT measurements')
        
        self.h5file.createTable(self.group, 'QuadrupoleEntity', QuadrupoleEntity,
                                       'Holds Electrode ABMN combinations.')

    def add_measurement(self, SliceID=0, MeasureID=None, DataTypeID=None, SensorEntityID=None, MeasureTime=None, Value=None, Stdev=None, SeqNum=None, QuadrupoleID=None, QuadrupoleKey=None, A_ID=None, B_ID=None, M_ID=None, N_ID=None, append=True, flush=True):
        """Add measurement to ERTTimeLapse.

        """

        if QuadrupoleID is None:
            # Get or create Quadrupole
            QuadrupoleID = self.get_or_create_quadrupole(QuadrupoleKey, 
                                                         A_ID, B_ID, M_ID, N_ID)
        else:
            # Test if QuadrupoleID exists...
            if len(self.group.QuadrupoleEntity.getWhereList('QuadrupoleID=="{0}"'.format(QuadrupoleID))) == 0:
                raise ValueError('QuadrupoleID {0} does not exist!').format(QuadrupoleID)

        row = super(H5ERTTimeLapseGroup, self).add_measurement(SliceID=SliceID, 
                    MeasureID=MeasureID, DataTypeID=DataTypeID, 
                    SensorEntityID=SensorEntityID, MeasureTime=MeasureTime, 
                    Value=Value, Stdev=Stdev, SeqNum=SeqNum, 
                    append=False, flush=False)
        
        MeasureID = row['MeasureID']
        row['QuadrupoleID'] = QuadrupoleID
        
        if append:
            row.append()
            if flush:
                # Flush all write operations to file
                self.group.Measurement.flush()
            return MeasureID
        else:
            return row

    def get_or_create_quadrupole(self, QuadrupoleKey=None, A_ID=None, B_ID=None, M_ID=None, N_ID=None):
        """Check if Quadrupole exists. If it does not, create it. In any case, 
        return the QuadrupoleID.
        
        Arguments may be the QuadrupoleKey (string if electrode ids: 'A;B;M;N')
        or the individual electrode IDs (A_ID, B_ID, M_ID and N_ID).
        
        """
        if QuadrupoleKey is None:
            # If QuadrupoleKey is not given, create it
            QuadrupoleKey = '{0:d};{1:d};{2:d};{3:d}'.format(A_ID, B_ID, 
                                                             M_ID, N_ID)
        elif A_ID is None or B_ID is None or M_ID is None or N_ID is None:
            # if individual electrodes are not given, create them
            A_ID, B_ID, M_ID, N_ID = list(map(int, QuadrupoleKey.split(';')))
            
        # Check if the QuadrupoleKey already exists... if it does return the ID
        QuadrupoleID = None
        if len(self.group.QuadrupoleEntity)>0:
            ix = self.group.QuadrupoleEntity.getWhereList('QuadrupoleKey=="{0}"'.format(QuadrupoleKey))
            if len(ix) > 0:
                QuadrupoleID = self.group.QuadrupoleEntity.QuadrupoleID[ix[0]]

        if QuadrupoleID is None:
            # If QuadrupoleKey does not exist, create it.
            if len(self.group.QuadrupoleEntity)>0:
                QuadrupoleID = np.max(self.group.QuadrupoleEntity.cols.QuadrupoleID)+1
            else:
                QuadrupoleID = 0
            row = group.QuadrupoleEntity.row
            row['QuadrupoleID'] = QuadrupoleID
            row['QuadrupoleKey'] = QuadrupoleKey
            row['A_ID'] = A_ID
            row['B_ID'] = B_ID
            row['M_ID'] = M_ID
            row['N_ID'] = N_ID
            row.append()
            group.QuadrupoleEntity.flush()

        return QuadrupoleID
