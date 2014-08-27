import unittest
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

config_path = os.path.join(module_path(), 'config')
data_path = os.path.join(module_path(), 'data')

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
        
        print "in test_empty_instance"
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
    
    def test_ewp_ez_instance(self):
        print "in test_ewp_ez_instance"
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
    
    def test_OHMfile_instance(self):
        print "in test_OHMfile_instance"
        ohm = ERT_data.OHM_file(self.ohmfile, 
                                eWPfile=self.eWPfile, 
                                eZfile=self.eZfile)
        self.assertIsInstance(ohm, ERT_data.OHM_file)
        
class OHMfileMultiConfigTestCase(unittest.TestCase):
    """Tests for ERT_data.OHM_file with multiple protocols"""
    
    def setUp(self):
        self.eWPfile = os.path.join(config_path, 'ILU-ERT-01.eWP')
        self.eZfile = os.path.join(config_path, 'ILU-ERT-01.eZ')
        self.ohmfile = os.path.join(data_path, r'LAB-TEST_140216162607.OHM')
        self.zipfile = os.path.join(data_path, r'140404.zip')
        
    def tearDown(self):
        pass
    
    def test_multiconfig_instance(self):
        print "in test_multiconfig_instance"
        
        ohm = ERT_data.OHM_file(self.ohmfile, 
                                eWPfile=self.eWPfile, 
                                eZfile=self.eZfile,
                                config_path=config_path)

        self.assertIsInstance(ohm, ERT_data.OHM_file)
        # Test iteration of electrodes
        i=0
        for e in ohm.iter_electrodes():
            i += 1
        self.assertEquals(i, 64)
        
        # Test iteration of data
        
        # Iterate over all data
        i=0
        for d in ohm.iter_data(sequence=None):
            i += 1
        self.assertEquals(i, 1625)
        
        # Iterate over specified list of sequence indices (= all data)
        i=0
        for d in ohm.iter_data(sequence=[0, 1]):
            i += 1
        self.assertEquals(i, 1625)
        
        # Iterate over only data in first sequence
        i=0
        for d in ohm.iter_data(sequence=0):
            i += 1
        self.assertEquals(i, 233)
        
        # Iterate over only data in second sequence
        i=0
        for d in ohm.iter_data(sequence=1):
            i += 1
        self.assertEquals(i, 1392)
        
        # Get all instrument settings
        cfg = ohm.get_parameters()
        self.assertEquals(len(cfg), 14) # right number of parameters returned
        
        # Get specific setting 'InstrumentSN'
        cfg2 = ohm.get_parameters(['InstrumentSN'])
        self.assertEquals(cfg2['InstrumentSN'], '2013373')

    def test_read_ohm_data(self):
        print "in test_read_ohm_data"
        
        # read data from normal .ohm file
        ohm = ERT_data.read_ohm_data(self.ohmfile, 
                                     eWPfile=self.eWPfile, 
                                     eZfile=self.eZfile,
                                     config_path=config_path)

        self.assertIsInstance(ohm, ERT_data.OHM_file)
        # Check number of electrodes
        self.assertEquals(len(ohm.electrodes), 64)
        
        # Get all instrument settings
        cfg = ohm.get_parameters()
        self.assertEquals(len(cfg), 14) # right number of parameters returned
                                     
        # Read data from zipped file
        filename = 'Gr64_140404123930.OHM'
        
        ohm = ERT_data.read_ohm_data(filename,
                                     zip_file=self.zipfile,
                                     eWPfile=self.eWPfile, 
                                     eZfile=self.eZfile,
                                     config_path=config_path)

        self.assertIsInstance(ohm, ERT_data.OHM_file)
        # Check number of electrodes
        self.assertEquals(len(ohm.electrodes), 64)
        
        # Get all instrument settings
        cfg = ohm.get_parameters()
        self.assertEquals(len(cfg), 14) # right number of parameters returned
        
    def test_read_all_in_zip(self):
        print "in test_read_all_in_zip"
        
        # Read all data from zipped file
        ohm_list = ERT_data.read_all_in_zip(zip_file=self.zipfile,
                                            eWPfile=self.eWPfile, 
                                            eZfile=self.eZfile,
                                            config_path=config_path)

        self.assertIsInstance(ohm_list, list) # It should be a list...
        self.assertEquals(len(ohm_list), 2) # ... of length 2
        
        for ohm in ohm_list:
            # Check number of electrodes
            self.assertEquals(len(ohm.electrodes), 64)
            
            # Get all instrument settings
            cfg = ohm.get_parameters()
            self.assertEquals(len(cfg), 14) # right number of parameters returned

            
class SplitOHMfileTestCase(unittest.TestCase):
    """Test for splitting ERT_data.OHM_file with single protocol"""
    
    def setUp(self):
        self.eWPfile = os.path.join(config_path, 'ILU-ERT-01.eWP')
        self.eZfile = os.path.join(config_path, 'ILU-ERT-01.eZ')
        self.ohmfile = os.path.join(data_path, r'ScGr64__140224120007.OHM')
        
    def tearDown(self):
        pass
    
    def test_split_ohm_data(self):
        print "in test_split_ohm_data"
        
        # Read the ohm file
        ohmfile = ERT_data.read_ohm_data(self.ohmfile,
                                          eWPfile=self.eWPfile, 
                                          eZfile=self.eZfile,
                                          config_path=config_path)

        self.assertIsInstance(ohmfile.data, list) # It should be a list...
        self.assertEquals(len(ohmfile.data), 1) # ... of length 1
        
        ohmfile.split(233, ['Sc64_9', 'Gr64_9'])
        
        self.assertIsInstance(ohmfile.data, list) # It should be a list...
        self.assertEquals(len(ohmfile.data), 2) # ... of length 2
        self.assertEquals(len(ohmfile.protocol_name), 2) # ... of length 2
        self.assertEquals(ohmfile.protocol_name[0], 'Sc64_9')
        self.assertEquals(len(ohmfile.data[0]), 233)
        self.assertEquals(len(ohmfile.protocol_type), 2) # ... of length 2
        self.assertEquals(len(ohmfile.data[1]), 1392)
        
        self.assertEquals(len(ohmfile.start_time), 2) # ... of length 2
        self.assertEquals(len(ohmfile.end_time), 2) # ... of length 2
        
        
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
