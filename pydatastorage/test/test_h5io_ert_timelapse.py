from __future__ import absolute_import
import unittest
import os
import os.path
import sys
import pdb
import datetime as dt

try:
    import h5io.datastore
except:
    from .. import h5io
    

try:
    import h5io.ert_timelapse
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

global h5f
h5f = None

h5_file_path = os.path.join(module_path(), 'h5_files')


# -----------------------------------------------------------------------------
# Setup and Teardown functions on module level
# -----------------------------------------------------------------------------

def setUpModule(*args, **kwargs):
    global h5f

    # Create new file (overwrite if exists)
    filename = os.path.join(h5_file_path, 'test1.h5')

    # apparently openFile writemode 'w' does not work, so clean up before...
    if os.path.exists(filename):
        os.remove(filename)
        
    h5f = h5io.datastore.DataStore(filename, 
                                   'Test file for: test_h5io.py',
                                   mode='a')
    h5f.open()
    
def tearDownModule(*args, **kwargs):
    h5f.close()
    

# -----------------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------------

class CreateTimeLapseDatasetTestCase(unittest.TestCase):
    """Tests for `pydatastorage/h5io/timelapse.py`."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_create_ERTTimeSeriesDataSet(self):
        """Is a ERTTimeLapseDataSet successfully created?"""

        # define table names, paths and titles
        tl1_name = 'ERTTimeLapse1'
        tl1_title = 'Test ERTTimeLapse'
        tl2_name = 'ERTTimeLapse2'
        tl2_title = 'Test ERTTimeLapse'
        pathname = '/DataSets'
        
        # what tables do we expect?
        tables = ['TimeSlice', 'Measurement', 'Sensor', 'SensorProperty',
                  'ParameterValue', 'ParameterString', 'DataFile',
                  'Quadrupole']
        
        # Create a TimeLapse data set
        tl1 = h5io.ert_timelapse.ERTTimeLapseDataSet(
                                        h5file=None, 
                                        group=h5f.h5file.root.DataSets,
                                        name=tl1_name,
                                        title=tl1_title)
        
        # Check its properties
        self.assertIsInstance(tl1, h5io.ert_timelapse.ERTTimeLapseDataSet)
        self.assertIsNotNone(tl1.group)
        self.assertEquals(tl1.group._v_pathname, '/'.join([pathname, tl1_name]))
        self.assertEquals(tl1.group._v_name, tl1_name)
        self.assertEquals(tl1.group._v_title, tl1_title)
        for t in tables:
            self.assertTrue(t in tl1.group._v_children)
        
        # check that the measurement table has a SliceID column
        self.assertTrue('SliceID' in tl1.Measurement.node.cols._v_colnames)

        # check that the measurement table has a QuadrupoleID column
        self.assertTrue('QuadrupoleID' in tl1.Measurement.node.cols._v_colnames)

        # check that the measurement table DOES NOT have a SensorID column
        self.assertFalse('SensorID' in tl1.Measurement.node.cols._v_colnames)        
        
        # check that the sensor property table has a SliceID column
        self.assertTrue('SliceID' in tl1.SensorProperty.node.cols._v_colnames)
        
        # Create a second time lapse data set
        tl2 = h5io.timelapse.TimeLapseDataSet(
                                h5file=h5f.h5file, 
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
        tl3 = h5io.ert_timelapse.ERTTimeLapseDataSet(
                                        group=h5f.h5file.root.DataSets,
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
    """Tests for `pydatastorage/h5io/ert_timelapse.py`."""
    
    def setUp(self):
        self.tl_name = 'TestERTTimeLapse'
        self.tl_title = 'Test ERTTimeLapse'
        self.pathname = '/DataSets'
                
        self.tl = h5io.ert_timelapse.ERTTimeLapseDataSet(
                                        group=h5f.h5file.root.DataSets,
                                        name=self.tl_name,
                                        title=self.tl_title)
        
        #self.date_tz_unaware = dt.datetime(2014,01,02,3,4,5)
        #self.date_tz_aware = self.date_tz_unaware.replace(
        #                                    tzinfo=dateutil.tz.tzutc())
        self.date_str = '2014-01-02 03:04:05+00:00'
        #self.epoch = '2000-01-01 00:00:00+00:00'
        
    def tearDown(self):
        pass
    
    def test_quadrupole_table(self):
        self.tl.Quadrupole.clear() # remove all rows
        self.tl.Sensor.clear() # remove all rows
        
        # Test that it is empty:
        self.assertEquals(len(self.tl.Quadrupole), 0)
        
        # Add a quadrupole
        qdata = dict(QuadrupoleID = 0,
                     QuadrupoleKey = '0;1;2;3',
                     A_ID = 0,
                     B_ID = 1,
                     M_ID = 2,
                     N_ID = 3)
        
        # Adding should raise ValueError, as no sensors are defined
        with self.assertRaisesRegexp(ValueError, 'electrodes do not exist'):
            qid = self.tl.Quadrupole.add(**qdata)
        
        # Add four sensors
        sdata = dict(SensorType = 'Electrode',
                     CoordX = 1234.,
                     CoordY = 5678.,
                     CoordZ = -12.)
        
        for s in xrange(10):
            sdata['SensorID'] = s
            sid = self.tl.Sensor.add(**sdata)
            self.assertEquals(sid, s) # SensorID returned is correct
        
        self.assertEquals(len(self.tl.Sensor), 10) # Table has now ten rows
        self.assertEquals(len(self.tl.Sensor.node.cols._v_colnames), 5) # The column count is correct

        # Adding should now be ok
        qid = self.tl.Quadrupole.add(**qdata)
            
        self.assertEquals(qid, 0) # QuadrupoleID returned is correct
        self.assertEquals(len(self.tl.Quadrupole), 1) # Table has now one row
        self.assertEquals(len(self.tl.Quadrupole.node.cols._v_colnames), 6) # The column count is correct

        self.assertEqual(self.tl.Quadrupole.node[qid]['QuadrupoleKey'], 
                                                                    '0;1;2;3')        
        self.assertEqual(self.tl.Quadrupole.node[qid]['A_ID'], 0)
        self.assertEqual(self.tl.Quadrupole.node[qid]['B_ID'], 1)
        self.assertEqual(self.tl.Quadrupole.node[qid]['M_ID'], 2)
        self.assertEqual(self.tl.Quadrupole.node[qid]['N_ID'], 3)
        
        # Specify only QuadrupoleKey when adding:
        qdata = dict(QuadrupoleID = 0,
                     QuadrupoleKey = '0;2;3;4')
        
        # Adding should fail, because QuadrupoleID must be unique
        with self.assertRaisesRegexp(ValueError, 'QuadrupoleID'):
            qid = self.tl.Quadrupole.add(**qdata)
        
        # When not specifying the QuadrupoleID, it should increase the ID by one
        qdata.pop('QuadrupoleID')
        qid = self.tl.Quadrupole.add(**qdata)

        self.assertEquals(qid, 1) # QuadrupoleID returned is correct
        self.assertEquals(len(self.tl.Quadrupole), 2) # Table has now two rows
        self.assertEqual(self.tl.Quadrupole.node[qid]['QuadrupoleKey'], 
                                                                    '0;2;3;4')
        self.assertEqual(self.tl.Quadrupole.node[qid]['A_ID'], 0)
        self.assertEqual(self.tl.Quadrupole.node[qid]['B_ID'], 2)
        self.assertEqual(self.tl.Quadrupole.node[qid]['M_ID'], 3)
        self.assertEqual(self.tl.Quadrupole.node[qid]['N_ID'], 4)        

        # Specify only IDs
        qdata = dict(A_ID = 0,
                     B_ID = 3,
                     M_ID = 4,
                     N_ID = 5)
        
        qid = self.tl.Quadrupole.add(**qdata)

        self.assertEquals(qid, 2) # QuadrupoleID returned is correct
        self.assertEquals(len(self.tl.Quadrupole), 3) # Table has three rows
        self.assertEqual(self.tl.Quadrupole.node[qid]['QuadrupoleKey'], 
                                                                    '0;3;4;5')
        self.assertEqual(self.tl.Quadrupole.node[qid]['A_ID'], 0)
        self.assertEqual(self.tl.Quadrupole.node[qid]['B_ID'], 3)
        self.assertEqual(self.tl.Quadrupole.node[qid]['M_ID'], 4)
        self.assertEqual(self.tl.Quadrupole.node[qid]['N_ID'], 5)
        
        # Adding the same quadrupole should return existing ID (no adding)
        qid = self.tl.Quadrupole.add(**qdata)

        self.assertEquals(qid, 2) # QuadrupoleID returned is correct
        self.assertEquals(len(self.tl.Quadrupole), 3) # Table has three rows        
        
        # Adding same quadrupole, but specifying wrong QuadrupoleID should fail
        qdata['QuadrupoleID'] = 0
        
        with self.assertRaisesRegexp(ValueError, 'QuadrupoleID'):
            qid = self.tl.Quadrupole.add(**qdata)
            
        # asking for a row returned (append=False) for an existing quadrupole
        # should fail, as no row is generated and thus cannot be returned.
        qdata['QuadrupoleID'] = None
        with self.assertRaisesRegexp(ValueError, 'row cannot be returned'):
            row = self.tl.Quadrupole.add(append=False, **qdata)
        
    def test_measurement_add(self):
        """Test adding time lapse measurements."""
        self.tl.TimeSlice.clear() # remove all rows
        self.tl.ParameterString.clear() # remove all rows
        self.tl.Quadrupole.clear() # remove all rows
        self.tl.Measurement.clear() # remove all rows
        
        # Test that they are empty:
        self.assertEquals(len(self.tl.TimeSlice), 0)
        self.assertEquals(len(self.tl.Measurement), 0)
        
        # data to add to measurement table
        mdata = dict(
                    MeasureID = None,
                    QuadrupoleID = 0,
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
        
        # Adding measurement should fail, because we have no 
        # Quadrupole with ID 0
        with self.assertRaisesRegexp(ValueError,'QuadrupoleID'):
            mid = self.tl.Measurement.add(**mdata)

        # Add some electrodes
        sdata = dict(SensorType = 'Electrode',
                     CoordX = 1234.,
                     CoordY = 5678.,
                     CoordZ = -12.)
        
        for s in xrange(10):
            sdata['SensorID'] = s
            sid = self.tl.Sensor.add(**sdata)
            self.assertEquals(sid, s) # SensorID returned is correct
            
        # data to add to Quadrupole table
        # Specify only IDs
        qdata = dict(A_ID = 0,
                     B_ID = 3,
                     M_ID = 4,
                     N_ID = 5)
        
        qid = self.tl.Quadrupole.add(**qdata)
        self.assertEqual(qid, 0)

        # Adding should now be ok, since we have added the sensor.        
        mid = self.tl.Measurement.add(**mdata)
        self.assertEqual(mid, 0)
        
        # Add a measurement, specifying the QuadrupoleKey 
        # instead of QuadrupoleID
        
        mdata = dict(
                    MeasureID = None,
                    QuadrupoleKey = '0;3;4;6',
                    SliceID = None,
                    TimeStamp = self.tl.get_timestamp(self.date_str),
                    DataTypeID = self.tl.get_datatypeid(Name='R'),
                    Value = 123.123,
                    Stdev = 0.123,
                    SeqNum = 0)
                    
        # Adding should fail, because the QuadrupoleKey is not found
        with self.assertRaisesRegexp(ValueError, 'QuadrupoleID'):
            mid = self.tl.Measurement.add(**mdata)
        
        # If using an existing quadrupole, it should work
        mdata['QuadrupoleKey'] = '0;3;4;5'
        mid = self.tl.Measurement.add(**mdata)
        self.assertEqual(mid, 1)
                    
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
