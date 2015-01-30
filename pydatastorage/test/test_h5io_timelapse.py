from __future__ import absolute_import
import unittest
import os
import os.path
import sys
import pdb
import datetime as dt
import numpy as np

try:
    import h5io
except:
    from .. import h5io

"""
Available assertion methods, callable within TestCase by invoking f.ex.:

self.assertRaises(func(), ValueError)

or

with self.assertRaises(ValueError):
    some_method_or_function_call(*args, **kwargs)

List of available assertions:
-----------------------------
unittest.TestCase.assertAlmostEqual            
unittest.TestCase.assertAlmostEquals           
unittest.TestCase.assertDictContainsSubset     
unittest.TestCase.assertDictEqual              
unittest.TestCase.assertEqual                  
unittest.TestCase.assertEquals                 
unittest.TestCase.assertFalse                  
unittest.TestCase.assertGreater                
unittest.TestCase.assertGreaterEqual           
unittest.TestCase.assertIn                 
unittest.TestCase.assertIs                 
unittest.TestCase.assertIsInstance         
unittest.TestCase.assertIsNone         
unittest.TestCase.assertIsNot          
unittest.TestCase.assertIsNotNone      
unittest.TestCase.assertItemsEqual     
unittest.TestCase.assertLess           
unittest.TestCase.assertLessEqual      
unittest.TestCase.assertListEqual      
unittest.TestCase.assertMultiLineEqual 
unittest.TestCase.assertNotAlmostEqual 
unittest.TestCase.assertNotAlmostEquals
unittest.TestCase.assertNotEqual
unittest.TestCase.assertNotEquals
unittest.TestCase.assertNotIn
unittest.TestCase.assertNotIsInstance
unittest.TestCase.assertNotRegexpMatches
unittest.TestCase.assertRaises
unittest.TestCase.assertRaisesRegexp
unittest.TestCase.assertRegexpMatches
unittest.TestCase.assertSequenceEqual
unittest.TestCase.assertSetEqual
unittest.TestCase.assertTrue
unittest.TestCase.assertTupleEqual
""" 

# -----------------------------------------------------------------------------
# Module initialization code
# -----------------------------------------------------------------------------

def module_path():
    """Return the path of the current module (filename is stripped away)"""
    def ensure_unicode(s):
        """ensure that string is unicode"""
        if not isinstance(s, unicode):
            encoding = sys.getfilesystemencoding()
            s = unicode(s, encoding)
        return s
            
    def we_are_frozen():
        # All of the modules are built-in to the interpreter, e.g., by py2exe
        return hasattr(sys, "frozen")
    
    if we_are_frozen():
        return os.path.dirname(ensure_unicode(sys.executable))
        
    return os.path.dirname(ensure_unicode(__file__))
    
    
# To make test suite callable from within ipython
# http://stackoverflow.com/questions/11536764/attempted-relative-import-in-non-package-even-with-init-py
if __name__ == '__main__' and __package__ is None:
    sys.path.append(os.path.dirname(os.path.abspath('.')))

global dstore
dstore = None
h5_file_path = os.path.join(module_path(), 'h5_files')


# -----------------------------------------------------------------------------
# Setup and Teardown functions on module level
# -----------------------------------------------------------------------------

def setUpModule(*args, **kwargs):
    global dstore

    # Create new file (overwrite if exists)
    filename = os.path.join(h5_file_path, 'test1.h5')

    # apparently openFile writemode 'w' does not work, so clean up before...
    if os.path.exists(filename):
        os.remove(filename)
        
    dstore = h5io.datastore.DataStore(filename, 
                                   'Test file for: test_h5io.py',
                                   mode='a')
    dstore.open()
    
def tearDownModule(*args, **kwargs):
    dstore.close()
    

# -----------------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------------

class CreateTimeLapseDatasetTestCase(unittest.TestCase):
    """Tests for `pydatastorage/h5io/timelapse.py`."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_create_TimeSeriesDataSet(self):
        """Is a TimeLapseDataSet successfully created?"""
        
        # define table names, paths and titles
        tl1_name = 'TimeLapse1'
        tl1_title = 'Test TimeLapse'
        tl2_name = 'TimeLapse2'
        tl2_title = 'Test TimeLapse'
        pathname = '/DataSets'
        
        # what tables do we expect?
        tables = ['TimeSlice', 'Measurement', 'Sensor', 'SensorProperty',
                  'ParameterValue', 'ParameterString', 'DataFile']
        
        # Create a TimeLapse data set
        tl1 = h5io.timelapse.TimeLapseDataSet(
                                        h5file=None, 
                                        group=dstore.h5file.root.DataSets,
                                        name=tl1_name,
                                        title=tl1_title)
        
        # Check its properties
        self.assertIsInstance(tl1, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl1.group)
        self.assertEquals(tl1.group._v_pathname, '/'.join([pathname, tl1_name]))
        self.assertEquals(tl1.group._v_name, tl1_name)
        self.assertEquals(tl1.group._v_title, tl1_title)
        for t in tables:
            self.assertTrue(t in tl1.group._v_children)
        
        # check that the measurement table has a SliceID column
        self.assertTrue('SliceID' in tl1.Measurement.node.cols._v_colnames)
        
        # check that the sensor property table has a SliceID column
        self.assertTrue('SliceID' in tl1.SensorProperty.node.cols._v_colnames)
        
        # Create a second time lapse data set
        tl2 = h5io.timelapse.TimeLapseDataSet(
                                h5file=dstore.h5file, 
                                path='/DataSets/{}'.format(tl2_name),
                                title=tl2_title)
        
        # Check its properties
        self.assertIsInstance(tl2, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl2.group)
        self.assertEquals(tl2.group._v_pathname, '/'.join([pathname, tl2_name]))
        self.assertEquals(tl2.group._v_name, tl2_name)
        self.assertEquals(tl2.group._v_title, tl2_title)
        for t in tables:
            self.assertTrue(t in tl1.group._v_children)

        # Now create a new instance of the data set created in tl1
        tl3 = h5io.timelapse.TimeLapseDataSet(
                                        group=dstore.h5file.root.DataSets,
                                        name=tl1_name)
        
        # Check that it is properly opened
        self.assertIsInstance(tl3, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl3.group)
        self.assertEquals(tl3.group._v_pathname, '/'.join([pathname, tl1_name]))
        self.assertEquals(tl3.group._v_name, tl1_name)
        self.assertEquals(tl3.group._v_title, tl1_title)
        
        # additional tests:
        self.assertEquals(tl3.title, tl1_title)
        self.assertIsInstance(tl3.timeepoch, dt.datetime)

        
class TimeLapseTablesTestCase(unittest.TestCase):
    """Tests for `pydatastorage/h5io/timelapse.py`."""
    
    def setUp(self):
        self.tl_name = 'TestTimeLapse'
        self.tl_title = 'Test TimeLapse'
        self.pathname = '/DataSets'
                
        self.tl = h5io.timelapse.TimeLapseDataSet(
                                        group=dstore.h5file.root.DataSets,
                                        name=self.tl_name,
                                        title=self.tl_title)
        
        #self.date_tz_unaware = dt.datetime(2014,01,02,3,4,5)
        #self.date_tz_aware = self.date_tz_unaware.replace(
        #                                    tzinfo=dateutil.tz.tzutc())
        self.date_str = '2014-01-02 03:04:05+00:00'
        #self.epoch = '2000-01-01 00:00:00+00:00'
        
    def tearDown(self):
        pass
        
    def test_timeslice_add(self):
        """Test adding time slices."""
        self.tl.TimeSlice.clear() # remove all rows
        self.tl.Sensor.clear() # remove all rows
        self.tl.ParameterValue.clear() # remove all rows
        self.tl.ParameterString.clear() # remove all rows
        
        # Test that it is empty:
        self.assertEquals(len(self.tl.Sensor), 0)
        
        # Add a slice
        sdata = dict(SliceID = 0,
                     TimeStamp = self.tl.get_timestamp(self.date_str),
                     ParameterSetID = -1)
        
        sid = self.tl.TimeSlice.add(**sdata)
        self.assertEquals(sid, 0) # SliceID returned is correct
        self.assertEquals(len(self.tl.TimeSlice), 1) # Table has now one row
        self.assertEquals(len(self.tl.TimeSlice.node.cols._v_colnames), 3) # The column count is correct
         
        # Add again, raises ValueError, because SliceID must be unique
        with self.assertRaisesRegexp(ValueError, 'SliceID'):
            sid = self.tl.TimeSlice.add(**sdata)
        
        # Add again, this time without specifying a SliceID
        sdata.pop('SliceID')
        sid = self.tl.TimeSlice.add(**sdata)
        self.assertEquals(sid, 1) # SliceID returned next available integer
        
        # Add again, this time with a ParameterSetID that does not exist
        sdata['ParameterSetID'] = 0
        with self.assertRaisesRegexp(ValueError, 'ParameterSetID'):
            sid = self.tl.TimeSlice.add(**sdata)
        
        # Add a parameter
        psdata = dict(ParameterSetID = 0,
                      Name = 'TestParameter',
                      Value = 'TestString')

        psid = self.tl.ParameterString.add(**psdata)
        self.assertEquals(psid, 0)
        
        # Add again, now the ParameterSetID does exist
        sid = self.tl.TimeSlice.add(**sdata)
        self.assertEquals(sid, 2) # SliceID returned next available integer
        
        
    def test_measurement_add(self):
        """Test adding time lapse measurements."""
        self.tl.TimeSlice.clear() # remove all rows
        self.tl.ParameterString.clear() # remove all rows
        self.tl.Sensor.clear() # remove all rows
        self.tl.Measurement.clear() # remove all rows
        
        # Test that they are empty:
        self.assertEquals(len(self.tl.TimeSlice), 0)
        self.assertEquals(len(self.tl.Measurement), 0)
        
        # data to add to measurement table
        mdata = dict(
                    MeasureID = None,
                    SensorID = 0,
                    SliceID = None,
                    TimeStamp = self.tl.get_timestamp(self.date_str),
                    DataTypeID = self.tl.get_datatypeid(Name='R'),
                    Value = 123.123,
                    Stdev = 0.123,
                    SeqNum = 0)
        
        # Adding fails because we have no TimeSlice with SliceID 0 (default)
        with self.assertRaisesRegexp(ValueError,'SliceID'):
            mid = self.tl.Measurement.add(**mdata)
        
        # Add a TimeSlice
        sldata = dict(SliceID = 0,
                     TimeStamp = self.tl.get_timestamp(self.date_str),
                     ParameterSetID = -1)
        
        slid = self.tl.TimeSlice.add(**sldata)
        
        # Adding measurement should fail, because we have no sensor with ID 0
        with self.assertRaisesRegexp(ValueError,'SensorID'):
            mid = self.tl.Measurement.add(**mdata)
        
        # data to add to Sensor table
        sdata = dict(SensorID = 0,
                     SensorType = 'TestSensor',
                     CoordX = 1234.,
                     CoordY = 5678.,
                     CoordZ = -15.)
        
        sid = self.tl.Sensor.add(**sdata)
        self.assertEqual(sid, 0)
        
        # Adding should now be ok, since we have added the sensor.
        mid = self.tl.Measurement.add(**mdata)
        self.assertEqual(mid, 0)

    def test_sensorproperty_add(self):
        """Test adding time lapse sensor property."""
        self.tl.TimeSlice.clear() # remove all rows
        self.tl.Sensor.clear() # remove all rows
        self.tl.SensorProperty.clear() # remove all rows
        self.tl.Measurement.clear() # remove all rows

        # add sensor property
        spdata = dict(
                   SensorID = 0,
                   TimeStamp = self.tl.get_timestamp(self.date_str),
                   Name = 'TestProperty',
                   DataTypeID = self.tl.get_datatypeid(Name='R'),
                   Value = 987.654,
                   Stdev = 1.734,
                   Masked = False,
                   SliceID = 0)
        
        # Adding fails as we have no TimeSlice with ID 0
        with self.assertRaisesRegexp(ValueError, 'SliceID'):
            sid = self.tl.SensorProperty.add(**spdata)
        
        # Use default (no SliceID) and try again
        spdata['SliceID'] = None
        
        # Fails because SensorID==0 does not exist in Sensor table
        with self.assertRaises(ValueError):
            sid = self.tl.SensorProperty.add(**spdata)
        
        # Add a Sensor to Sensor table
        sdata = dict(SensorID = 0,
                     SensorType = 'TestSensor',
                     CoordX = 1234.,
                     CoordY = 5678.,
                     CoordZ = -15.)

        sid = self.tl.Sensor.add(**sdata)
        self.assertEqual(sid, 0)
        
        # Now add again a Sensor Property
        sid = self.tl.SensorProperty.add(**spdata)
        self.assertEquals(sid, 0) # SensorID returned is correct
        self.assertEquals(len(self.tl.SensorProperty), 1) # Table has now one row
        self.assertEquals(len(self.tl.SensorProperty.node.cols._v_colnames), 8) # The column count is correct

        
class TemplateTestCase(unittest.TestCase):
    """Tests for some new module or class etc."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_module_function_or_class_method(self):
        """What is tested here?"""
        self.assertTrue(True)
        
        
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
