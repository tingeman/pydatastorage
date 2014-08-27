from __future__ import absolute_import
import unittest
import os
import os.path
import sys
import pdb
import datetime as dt
import dateutil.tz
import tables

# To make test suite callable from within ipython
# http://stackoverflow.com/questions/11536764/attempted-relative-import-in-non-package-even-with-init-py
if __name__ == '__main__' and __package__ is None:
    sys.path.append(os.path.dirname(os.path.abspath('.')))

try:
    import h5io
except:
    from .. import h5io
    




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


dstore = None
h5_file_path = os.path.join(module_path(), 'h5_files')


def setUpModule(*args, **kwargs):
    global dstore, dstore_reopen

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
                                        group=dstore.h5file.root.DataSets,
                                        name=ts1_name,
                                        title=ts1_title)
        
        self.assertIsInstance(ts1, h5io.timeseries.TimeSeriesDataSet)
        self.assertIsNotNone(ts1.group)
        self.assertEquals(ts1.group._v_pathname, '/'.join([pathname, ts1_name]))
        self.assertEquals(ts1.group._v_name, ts1_name)
        self.assertEquals(ts1.group._v_title, ts1_title)

        ts2 = h5io.timeseries.TimeSeriesDataSet(
                                h5file=dstore.h5file, 
                                path='/DataSets/{}'.format(ts2_name),
                                title=ts2_title)

        self.assertIsInstance(ts2, h5io.timeseries.TimeSeriesDataSet)
        self.assertIsNotNone(ts2.group)
        self.assertEquals(ts2.group._v_pathname, '/'.join([pathname, ts2_name]))
        self.assertEquals(ts2.group._v_name, ts2_name)
        self.assertEquals(ts2.group._v_title, ts2_title)

        ts3 = h5io.timeseries.TimeSeriesDataSet(
                                        group=dstore.h5file.root.DataSets,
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
                                        group=dstore.h5file.root.DataSets,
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
                                            group=dstore.h5file.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=123)
        
        # date is time zone unaware, so it should not compare to epoch
        with self.assertRaises(TypeError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=dstore.h5file.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_tz_unaware)

        # Should raise ValueError as the dates do not match.
        with self.assertRaises(ValueError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=dstore.h5file.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_tz_aware)
        
        # Should raise ValueError as the dates do not match.
        with self.assertRaises(ValueError):
            h5io.timeseries.TimeSeriesDataSet(
                                            group=dstore.h5file.root.DataSets,
                                            name=self.ts_name,
                                            timeepoch=self.date_str)
        
        # Should be ok as the dates do match.
        ts = h5io.timeseries.TimeSeriesDataSet(
                                        group=dstore.h5file.root.DataSets,
                                        name=self.ts_name,
                                        timeepoch=self.epoch)
        
        self.assertIsInstance(ts, h5io.timeseries.TimeSeriesDataSet)
        

        
    def test_create_MeasurementTable(self):
        """Is a MeasurementTable successfully created?"""
        
        # The constructor is in the BaseTable class, which all the Table classes
        # inherit from, so if one table is correctly constructed, they all will
        # be.
        mtab = h5io.timeseries.SeriesMeasurementTable(
                    dstore.h5file.root.DataSets.TestTimeSeries)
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
        # Except any wrapper classes
        for t in self.ts._tables:
            if t != 'ParameterSet':
                self.assertTrue(t in self.ts.group._v_children)
        
        # check that they are available as attributes
        for t in self.ts._tables:
            self.assertTrue(hasattr(self.ts, t))
   
    def test_timestamp_conversion(self):
        tab = h5io.timeseries.SeriesMeasurementTable(
                        dstore.h5file.root.DataSets.TestTimeSeries)

        t = dt.datetime.utcnow().replace(tzinfo=dateutil.tz.tzutc())
        ts = self.ts.get_timestamp(t)
        self.assertIsInstance(ts, long)
        
        t2 = self.ts.get_time(ts)
        self.assertEquals(t.replace(microsecond=0),t2)
        
    def test_get_datatypeid(self):
        datatypeid = self.ts.get_datatypeid(Name='R')
        self.assertEquals(datatypeid, 5)
        
        with self.assertRaises(ValueError):
            datatypeid = self.ts.get_datatypeid(Name=
                                                        'This does not exist')

    def test_sensor_table(self):
        # Clear sensor table (remove all rows)
        self.ts.Sensor.clear()
        
        # Test that it is empty:
        self.assertEquals(len(self.ts.Sensor), 0)
        
        # Add a sensor
        sdata = dict(SensorID = 0,
                     SensorType = 'TestSensor',
                     CoordX = 1234.,
                     CoordY = 5678.,
                     CoordZ = -12.)
        
        sid = self.ts.Sensor.add(**sdata)
        self.assertEquals(sid, 0) # SensorID returned is correct
        self.assertEquals(len(self.ts.Sensor), 1) # Table has now one row
        self.assertEquals(len(self.ts.Sensor.node.cols._v_colnames), 5) # The column count is correct
         
        # Add again, raises ValueError, because SensorID must be unique
        with self.assertRaises(ValueError):
            sid = self.ts.Sensor.add(**sdata)
        
        # Add again, this time without specifying a SensorID
        sdata.pop('SensorID')
        sid = self.ts.Sensor.add(**sdata)
        self.assertEquals(sid, 1) # SensorID returned next available integer
        
    def test_add_measurement(self):
        # ensure that Measurement table is empty by removing it,
        # and adding it again
        self.ts.Measurement.node.remove()
        with self.assertRaises(KeyError):
            self.ts.group._v_children['Measurement']
        mtbl = h5io.timeseries.SeriesMeasurementTable(self.ts.group)
        self.assertIsInstance(mtbl, h5io.timeseries.SeriesMeasurementTable)
        self.assertTrue(mtbl.group._v_isopen)
        self.ts.Measurement = mtbl

        # ensure that Sensor table is empty by removing it,
        # and adding it again
        self.ts.Sensor.node.remove()
        with self.assertRaises(KeyError):
            self.ts.group._v_children['Sensor']
        stbl = h5io.timeseries.SensorEntityTable(self.ts.group)
        self.assertIsInstance(stbl, h5io.timeseries.SensorEntityTable)
        self.assertTrue(stbl.group._v_isopen)
        self.ts.Sensor = stbl        
        
        # data to add to measurement table
        mdata = dict(
                    TimeStamp = self.ts.get_timestamp(self.date_str),
                    DataTypeID = self.ts.get_datatypeid(Name='R'),
                    Value = 123.123,
                    Stdev = 0.123,
                    SensorID = 0)
            
        # Adding should fail, because we have no sensor with ID 0
        with self.assertRaises(ValueError):
            mid = self.ts.Measurement.add(**mdata)

        # data to add to Sensor table
        sdata = dict(
                    SensorID = 0,
                    SensorType = 'TestSensor',
                    CoordX = 1234.,
                    CoordY = 5678.,
                    CoordZ = -15.)

        sid = self.ts.Sensor.add(**sdata)
        self.assertEqual(sid, 0)
        
        # Adding should now be ok, since we have added the sensor.
        mid = self.ts.Measurement.add(**mdata)
        self.assertEqual(mid, 0)

        # Adding another row should now give us MeasureID = 1 (max in table + 1)
        # unless we specifically specify the MeasureID
        mid = self.ts.Measurement.add(**mdata)
        self.assertEqual(mid, 1)
        
        # add another sensor with same SensorID, and see that it fails
        with self.assertRaises(ValueError):
            sid = self.ts.Sensor.add(**sdata)
        
    def test_sensorproperty_table(self):
        # Clear sensorproperty table (remove all rows)
        self.ts.SensorProperty.clear()
        
        # Test that it is empty:
        self.assertEquals(len(self.ts.SensorProperty), 0)
        
        # Clear sensor table (remove all rows)
        self.ts.Sensor.clear()
        self.assertEquals(len(self.ts.Sensor), 0)
        
        # Add a sensorproperty
        spdata = dict(
                   SensorID = 0,
                   TimeStamp = self.ts.get_timestamp(self.date_tz_aware),
                   Name = 'TestProperty',
                   DataTypeID = self.ts.get_datatypeid(Name='R'),
                   Value = 987.654,
                   Stdev = 1.734,
                   Masked = False)
        
        # Fails because SensorID==0 does not exist in Sensor table
        with self.assertRaises(ValueError):
            sid = self.ts.SensorProperty.add(**spdata)
        
        # Add a Sensro to Sensor table
        sdata = dict(
                    SensorID = 0,
                    SensorType = 'TestSensor',
                    CoordX = 1234.,
                    CoordY = 5678.,
                    CoordZ = -15.)

        sid = self.ts.Sensor.add(**sdata)
        self.assertEqual(sid, 0)
        
        # Now add again a Sensor Property
        sid = self.ts.SensorProperty.add(**spdata)
        self.assertEquals(sid, 0) # SensorID returned is correct
        self.assertEquals(len(self.ts.SensorProperty), 1) # Table has now one row
        self.assertEquals(len(self.ts.SensorProperty.node.cols._v_colnames), 7) # The column count is correct
         
        # Add again, this time without specifying a SensorID
        # Should raise a value error
        spdata.pop('SensorID')
        with self.assertRaises(TypeError):
            sid = self.ts.SensorProperty.add(**spdata)
            
        # Try adding without time stamp
        spdata['SensorID'] = 0
        spdata.pop('TimeStamp')
        with self.assertRaises(TypeError):
            sid = self.ts.SensorProperty.add(**spdata)

    def test_parametervalue_table(self):
        # Clear ParameterValue table (remove all rows)
        self.ts.ParameterValue.clear()
        self.ts.ParameterString.clear()
        
        # Test that it is empty:
        self.assertEquals(len(self.ts.ParameterValue), 0)
        
        # Add a parameter
        pvdata = dict(
                   ParameterSetID = 0,
                   Name = 'TestParameter',
                   DataTypeID = self.ts.get_datatypeid(Name='Stacks'),
                   Value = 10)
        
        psid = self.ts.ParameterValue.add(**pvdata)
        self.assertEquals(psid, 0)
        self.assertEquals(len(self.ts.ParameterValue), 1) # Table has now one row
        self.assertEquals(len(self.ts.ParameterValue.node.cols._v_colnames), 4) # The column count is correct
        
        # Add again, this time without specifying a ParameterSetID
        pvdata.pop('ParameterSetID')
        psid = self.ts.ParameterValue.add(**pvdata)
        self.assertEquals(psid, 1)
        self.assertEquals(len(self.ts.ParameterValue), 2) # Table has now two rows

    def test_parameterstring_table(self):
        # Clear ParameterString table (remove all rows)
        self.ts.ParameterString.clear()
        self.ts.ParameterValue.clear()
        
        # Test that it is empty:
        self.assertEquals(len(self.ts.ParameterString), 0)
        
        # Add a parameter
        psdata = dict(ParameterSetID = 0,
                      Name = 'TestParameter',
                      Value = 'TestString')
        
        psid = self.ts.ParameterString.add(**psdata)
        self.assertEquals(psid, 0)
        self.assertEquals(len(self.ts.ParameterString), 1) # Table has now one row
        self.assertEquals(len(self.ts.ParameterString.node.cols._v_colnames), 3) # The column count is correct
        
        # Add again, this time without specifying a ParameterSetID
        psdata.pop('ParameterSetID')
        psid = self.ts.ParameterString.add(**psdata)
        self.assertEquals(psid, 1)
        self.assertEquals(len(self.ts.ParameterString), 2) # Table has now two rows        

    def test_parameter_string_and_value(self):
        pst = self.ts.ParameterString
        pvt = self.ts.ParameterValue
        
        pst.clear() # remove all rows
        pvt.clear() # remove all rows
        
        psdata = dict(Name = 'TestParameter',
                      Value = 'TestString')
        
        pvdata = dict(Name = 'TestParameter',
                      DataTypeID = self.ts.get_datatypeid(Name='Stacks'),
                      Value = 10)
        
        psid = pst.add(**psdata)
        self.assertEquals(psid, 0) # This is the first parameter set
        psid = pvt.add(**pvdata)
        self.assertEquals(psid, 1) # This is the second one, although first PV
        psid = pst.add(**psdata)
        self.assertEquals(psid, 2) # This is the third parameter set
        psid = pvt.add(**pvdata)
        self.assertEquals(psid, 3) # This is the fourth parameter set
        self.assertEquals(len(pst), 2) # Table has now two rows
        self.assertEquals(len(pvt), 2) # Table has now two rows
        
    def test_parameterset_wrapper(self):
        ppt = self.ts.ParameterSet
        
        pst = self.ts.ParameterSet.ParameterString
        pvt = self.ts.ParameterSet.ParameterValue
        pst.clear() # remove all rows
        pvt.clear() # remove all rows
        
        # Add first (string) parameter
        psdata = dict(Name = 'TestString',
                      Value = 'TestString')
        
        psid = ppt.add(**psdata)
        self.assertEquals(psid, 0) # This is the first parameter set
        self.assertEquals(len(pst), 1) # ParameterString Table has now one row
        self.assertEquals(len(pvt), 0) # ParameterValue Table is empty
        
        # add second (value) parameter to new parameter set
        pvdata = dict(Name = 'TestValue',
                      DataTypeID = self.ts.get_datatypeid(Name='Stacks'),
                      Value = 10)
        
        psid = pvt.add(**pvdata)
        self.assertEquals(psid, 1) # This is the second one, although first PV
        self.assertEquals(len(pst), 1) # ParameterString Table has now one row
        self.assertEquals(len(pvt), 1) # ParameterValue Table has now one row
        
        ps = ppt.get(ParameterSetID=0)
        self.assertEquals(len(ps), 1) # only one parameter in set

        # Add another parameter, to existing parameter set
        psdata['ParameterSetID'] = 1
        psid = ppt.add(**psdata)
        self.assertEquals(psid, 1) # Added to the correct parameter set?
        self.assertEquals(len(pst), 2) # ParameterString Table has now two rows
        self.assertEquals(len(pvt), 1) # ParameterValue Table has one row
        
        ps = ppt.get(ParameterSetID=1)
        self.assertEquals(len(ps), 2) # now there are two parameters in set
        
        # test get ID list
        psids = ppt.get_ID_list()
        self.assertItemsEqual(psids, [0,1])
        
        # test identical methods
        self.assertTrue(ppt.identical([psdata], 0))
        self.assertFalse(ppt.identical([pvdata], 1))
        self.assertTrue(ppt.identical([psdata,pvdata], 1))
        
        # test find
        
        # find searching last five parameter sets
        psid = ppt.find([psdata])
        self.assertEquals(psid, 0)
        
        # find searching all parameter sets
        psid = ppt.find([psdata])
        self.assertEquals(psid, 0)
        
        # find searching all parameter sets
        psid = ppt.find([psdata, pvdata])
        self.assertEquals(psid, 1)

        # find searching for non existing parameter set
        psid = ppt.find([pvdata], None)
        self.assertIsNone(psid)

        # find existing parameter set but specifying index_list which
        # does not include it
        psid = ppt.find([psdata, pvdata], [0])
        self.assertIsNone(psid)
        
        
    def test_datafile_add(self):
        dft = self.ts.DataFile
        dft.clear() # Remove all rows
        
        dfdata = dict(FileName = '/test/test_file.txt')
        dfid = dft.add(**dfdata)
        self.assertEquals(dfid, 0) # This is the first file
        self.assertEquals(len(dft), 1) # Table has one row
        for row in dft.node.read_where('FileID == {0}'.format(dfid)):
            self.assertFalse(row['ImportComplete'])

        dft.set_import_complete(dfid, True)
        for row in dft.node.read_where('FileID == {0}'.format(dfid)):
            self.assertTrue(row['ImportComplete'])
        
        with self.assertRaises(ValueError):
            dft.set_import_complete(dfid, 'BadValue')
        
        dfid = dft.add(**dfdata)
        self.assertEquals(dfid, 1) # This is the first file
        self.assertEquals(len(dft), 2) # Table has one row
        
        
        
        
        
        
        
        
        
if __name__ == '__main__':
    unittest.main()
