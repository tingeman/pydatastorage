import unittest
import inspect
import os
import os.path
import sys
import pdb
import datetime as dt

import h5io.DataFile
import h5io.timelapse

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

# To make test suite callable from within ipython
# http://stackoverflow.com/questions/11536764/attempted-relative-import-in-non-package-even-with-init-py
if __name__ == '__main__' and __package__ is None:
    sys.path.append(os.path.dirname(os.path.abspath('.')))


h5f = None
module_path = os.path.dirname(os.path.abspath(
                            inspect.getfile(inspect.currentframe())))
h5_file_path = os.path.join(module_path, 'h5_files')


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
        
    h5f = h5io.DataFile.H5DataFile(filename, 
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
    
    def test_create_TimeSeriesDataSet(self):
        """Is a TimeLapseDataSet successfully created?"""
        tl1_name = 'TimeLapse1'
        tl1_title = 'Test TimeLapse'
        tl2_name = 'TimeLapse2'
        tl2_title = 'Test TimeLapse'
        pathname = '/DataSets'
        
        tl1 = h5io.timelapse.TimeLapseDataSet(
                                        h5file=None, 
                                        group=h5f.filehandle.root.DataSets,
                                        name=tl1_name,
                                        title=tl1_title)
        
        self.assertIsInstance(tl1, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl1.group)
        self.assertEquals(tl1.group._v_pathname, '/'.join([pathname, tl1_name]))
        self.assertEquals(tl1.group._v_name, tl1_name)
        self.assertEquals(tl1.group._v_title, tl1_title)

        tl2 = h5io.timelapse.TimeLapseDataSet(
                                h5file=h5f.filehandle, 
                                path='/DataSets/{}'.format(tl2_name),
                                title=tl2_title)

        self.assertIsInstance(tl2, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl2.group)
        self.assertEquals(tl2.group._v_pathname, '/'.join([pathname, tl2_name]))
        self.assertEquals(tl2.group._v_name, tl2_name)
        self.assertEquals(tl2.group._v_title, tl2_title)

        tl3 = h5io.timelapse.TimeLapseDataSet(
                                        group=h5f.filehandle.root.DataSets,
                                        name=tl1_name)
        
        self.assertIsInstance(tl3, h5io.timelapse.TimeLapseDataSet)
        self.assertIsNotNone(tl3.group)
        self.assertEquals(tl3.group._v_pathname, '/'.join([pathname, tl1_name]))
        self.assertEquals(tl3.group._v_name, tl1_name)
        self.assertEquals(tl3.group._v_title, tl1_title)
        
        # additional tests:
        self.assertEquals(tl3.title, tl1_title)
        self.assertIsInstance(tl3.timeepoch, dt.datetime)

        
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
