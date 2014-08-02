from __future__ import absolute_import
import unittest
import inspect
import os
import os.path
import sys
import pdb
import datetime as dt
import dateutil.tz

# To make test suite callable from within ipython
# http://stackoverflow.com/questions/11536764/attempted-relative-import-in-non-package-even-with-init-py
if __name__ == '__main__' and __package__ is None:
    sys.path.append(os.path.dirname(os.path.abspath('.')))

import h5io.DataFile
import h5io.timeseries



"""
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

h5f = None
module_path = os.path.dirname(os.path.abspath(
                            inspect.getfile(inspect.currentframe())))
h5_file_path = os.path.join(module_path, 'h5_files')


def setUpModule(*args, **kwargs):
    global h5f, h5f_reopen

    # Create new file (overwrite if exists)
    filename = os.path.join(h5_file_path, 'test1.h5')

    # apparently openFile writemode 'w' does not work, so clean up before...
    if os.path.exists(filename):
        os.remove(filename)
        
    h5f = h5io.DataFile.H5DataFile(filename, 
                                   'Test file for: test_h5io.py',
                                   mode='a')
    h5f.open()
    
    
def tearDownModule(*args, **kwargs):
    h5f.close()

    

class CreateDatasetTestCase(unittest.TestCase):
    """Tests for `pydatastorage/h5io/timeseries.py`."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_create_TimeSeriesDataSet(self):
        """Is a TimeSeriesDataSet successfully created?"""
        ts1_name = 'TimeSeries1'
        ts1_title = 'Test TimeSeries'
        ts2_name = 'TimeSeries2'
        ts2_title = 'Test TimeSeries'
        pathname = '/DataSets'
        
        ts1 = h5io.timeseries.TimeSeriesDataSet(
                                        h5file=None, 
                                        group=h5f.filehandle.root.DataSets,
                                        name=ts1_name,
                                        title=ts1_title)
        
        self.assertIsInstance(ts1, h5io.timeseries.TimeSeriesDataSet)
        self.assertIsNotNone(ts1.group)
        self.assertEquals(ts1.group._v_pathname, '/'.join([pathname, ts1_name]))
        self.assertEquals(ts1.group._v_name, ts1_name)
        self.assertEquals(ts1.group._v_title, ts1_title)

        ts2 = h5io.timeseries.TimeSeriesDataSet(
                                h5file=h5f.filehandle, 
                                path='/DataSets/{}'.format(ts2_name),
                                title=ts2_title)

        self.assertIsInstance(ts2, h5io.timeseries.TimeSeriesDataSet)
        self.assertIsNotNone(ts2.group)
        self.assertEquals(ts2.group._v_pathname, '/'.join([pathname, ts2_name]))
        self.assertEquals(ts2.group._v_name, ts2_name)
        self.assertEquals(ts2.group._v_title, ts2_title)

        ts3 = h5io.timeseries.TimeSeriesDataSet(
                                        group=h5f.filehandle.root.DataSets,
                                        name=ts1_name)
        
        self.assertIsInstance(ts3, h5io.timeseries.TimeSeriesDataSet)
        self.assertIsNotNone(ts3.group)
        self.assertEquals(ts3.group._v_pathname, '/'.join([pathname, ts1_name]))
        self.assertEquals(ts3.group._v_name, ts1_name)
        self.assertEquals(ts3.group._v_title, ts1_title)
        
        # additional tests:
        self.assertEquals(ts3.title, ts1_title)
        self.assertIsInstance(ts3.timeepoch, dt.datetime)
        
     
class TimeSeriesDataSetTestCase(unittest.TestCase):

    def setUp(self):
        self.ts_name = 'TestTimeSeries'
        self.ts_title = 'Test TimeSeries'
        self.pathname = '/DataSets'
                
        self.ts = h5io.timeseries.TimeSeriesDataSet(
                                        group=h5f.filehandle.root.DataSets,
                                        name=self.ts_name,
                                        title=self.ts_title)
        
        self.date_tz_unaware = dt.datetime(2014,01,02,3,4,5)
        self.date_tz_aware = self.date_tz_unaware.replace(
                                            tzinfo=dateutil.tz.tzutc())
        self.date_str = '2014-01-02 03:04:05+00:00'
        self.epoch = '2000-01-01 00:00:00+00:00'
        
    def tearDown(self):
        pass

    def test_pass_wrong_epoch_to_TimeSeriesCreator(self):
        
        with self.assertRaises(TypeError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=h5f.filehandle.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=123)
        
        # date is time zone unaware, so it should not compare to epoch
        with self.assertRaises(TypeError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=h5f.filehandle.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_tz_unaware)

        # Should raise ValueError as the dates do not match.
        with self.assertRaises(ValueError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=h5f.filehandle.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_tz_aware)
        
        # Should raise ValueError as the dates do not match.
        with self.assertRaises(ValueError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=h5f.filehandle.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_str)
        
        # Should be ok as the dates do match.
        ts = h5io.timeseries.TimeSeriesDataSet(
                                        group=h5f.filehandle.root.DataSets,
                                        name=self.ts_name,
                                        timeepoch=self.epoch)
        
        self.assertIsInstance(ts, h5io.timeseries.TimeSeriesDataSet)
        

        
    def test_create_MeasurementTable(self):
        """Is a MeasurementTable successfully created?"""
        
        mtab = h5io.timeseries.SeriesMeasurementTable(
                    h5f.filehandle.root.DataSets.TestTimeSeries)
        self.assertIsInstance(mtab, h5io.timeseries.SeriesMeasurementTable)
        self.assertTrue(hasattr(mtab, 'add'))
        self.assertTrue(hasattr(mtab, 'update'))
        self.assertTrue(hasattr(mtab, 'delete'))
        self.assertEquals(mtab.node._v_pathname, 
                          '/DataSets/TestTimeSeries/Measurement')
        self.assertEquals(mtab.node._v_name, 'Measurement')
        self.assertEquals(mtab.node._v_title, 'Holds actual measurements')
        
        # Test new structure with description inside class
        self.assertTrue(hasattr(mtab, '_description'))
        self.assertNotEquals(mtab._description, {})
        
        # mtab._description should have been expanded
        self.assertGreater(len(mtab._description), 1)
        self.assertEquals(len(mtab._description), 8)
        
        # but the base class should still have only 7 
        self.assertEquals(
                    len(h5io.timeseries.BaseMeasurementTable._description), 7)
    
    def test_timeseries_tables_created(self):
        # Check that all tables have been created in group
        for t in self.ts._tables:
            self.assertTrue(t in self.ts.group._v_children)
        
        # check that they are available as attributes
        for t in self.ts._tables:
            self.assertTrue(hasattr(self.ts, t))
   
    def test_timestamp_conversion(self):
        tab = h5io.timeseries.SeriesMeasurementTable(
                        h5f.filehandle.root.DataSets.TestTimeSeries)

        t = dt.datetime.utcnow().replace(tzinfo=dateutil.tz.tzutc())
        ts = tab.get_timestamp(t)
        self.assertIsInstance(ts, long)
        
        t2 = tab.get_time(ts)
        self.assertEquals(t.replace(microsecond=0),t2)
        
    def test_get_datatypeid(self):
        datatypeid = self.ts.Measurement.get_datatypeid(Name='R')
        self.assertEquals(datatypeid, 5)
        
        with self.assertRaises(ValueError):
            datatypeid = self.ts.Measurement.get_datatypeid(Name=
                                                        'This does not exist')
        
    
    
if __name__ == '__main__':
    unittest.main()
