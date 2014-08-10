import unittest
import inspect
import os
import os.path
import sys
import pdb

try:
    import ERT_data
except:
    from .. import ERT_data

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


module_path = os.path.dirname(os.path.abspath(
                            inspect.getfile(inspect.currentframe())))

config_path = os.path.join(module_path, 'config')
data_path = os.path.join(module_path, 'data')

# -----------------------------------------------------------------------------
# Setup and Teardown functions on module level
# -----------------------------------------------------------------------------

def setUpModule(*args, **kwargs):
    pass
    
def tearDownModule(*args, **kwargs):
    pass
    

# -----------------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------------
    
class ERTdataTestCase(unittest.TestCase):
    """Tests for ERT_data"""
    
    def setUp(self):
        self.eWPfile = os.path.join(config_path, 'ILU-ERT-01.eWP')
        self.eZfile = os.path.join(config_path, 'ILU-ERT-01.eZ')
        
    def tearDown(self):
        pass
    
    def test_empty_instance(self):
        """What is tested here?"""
        ert = ERT_data.ERTdata()
        self.assertIsInstance(ert, ERT_data.ERTdata)
        self.assertEquals(len(ert.electrodes), 0) # we have no electrodes
        
        # add eWP data
        ert.read_eWP(self.eWPfile)
        self.assertEquals(len(ert.electrodes), 64) # now we have 64 electrodes
        
        self.assertEquals(ert.electrodes['UTMX'].count(), 64)
        self.assertEquals(ert.electrodes['UTMY'].count(), 64)
        self.assertEquals(ert.electrodes['X'].count(), 0)
        self.assertEquals(ert.electrodes['Y'].count(), 0)
        self.assertEquals(ert.electrodes['Z'].count(), 0)
        
        # add eWP data
        ert.read_eZ(self.eZfile)
        
        self.assertEquals(ert.electrodes['X'].count(), 0)
        self.assertEquals(ert.electrodes['Y'].count(), 0)
        self.assertEquals(ert.electrodes['Z'].count(), 64)
    
    def test_ewp_wz_instance(self):
        ert = ERT_data.ERTdata(eWPfile=self.eWPfile,
                               eZfile=self.eZfile)
        self.assertIsInstance(ert, ERT_data.ERTdata)
        self.assertEquals(len(ert.electrodes), 64) # we have no electrodes
        
        self.assertEquals(ert.electrodes['UTMX'].count(), 64)
        self.assertEquals(ert.electrodes['UTMY'].count(), 64)
        self.assertEquals(ert.electrodes['X'].count(), 0)
        self.assertEquals(ert.electrodes['Y'].count(), 0)
        self.assertEquals(ert.electrodes['Z'].count(), 64)

class OHMfileTestCase(unittest.TestCase):
    """Tests for ERT_data.OHM_file"""
    
    def setUp(self):
        self.eWPfile = os.path.join(config_path, 'ILU-ERT-01.eWP')
        self.eZfile = os.path.join(config_path, 'ILU-ERT-01.eZ')
        self.ohmfile = os.path.join(data_path, r'Sc64_140521120008.OHM')
        
    def tearDown(self):
        pass
    
    def test_empty_instance(self):
        ohm = ERT_data.OHM_file(self.ohmfile, self.eWPfile, self.eZfile)
        self.assertIsInstance(ohm, ERT_data.OHM_file)
        
        pdb.set_trace()
        
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
