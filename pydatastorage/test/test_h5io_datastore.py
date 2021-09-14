from __future__ import absolute_import
import unittest
import os
import os.path
import sys
import pdb
import datetime as dt
import numpy as np


try:
    import h5io.datastore
except:
    from .. import h5io

try:
    import h5io.timelapse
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

#global h5f
#h5f = None
h5_file_path = os.path.join(module_path(), 'h5_files')


# -----------------------------------------------------------------------------
# Setup and Teardown functions on module level
# -----------------------------------------------------------------------------

def setUpModule(*args, **kwargs):
#    global h5f
#
#    # Create new file (overwrite if exists)
#    filename = os.path.join(h5_file_path, 'test1.h5')
#
#    # apparently openFile writemode 'w' does not work, so clean up before...
#    if os.path.exists(filename):
#        os.remove(filename)
#        
#    h5f = h5io.DataFile.H5DataFile(filename, 
#                                   'Test file for: test_h5io.py',
#                                   mode='a')
#    h5f.open()
    pass
    
def tearDownModule(*args, **kwargs):
    #global h5f
    #h5f.close()
    pass
    

# -----------------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------------

class CreateDataStoreTestCase(unittest.TestCase):
    """Tests for some new module or class etc."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
        
    def test_create_datastore(self):
        """Create a datastore file"""

        #global h5f
        # Create new file (overwrite if exists)
        filename = os.path.join(h5_file_path, 'test1.h5')

        # apparently openFile writemode 'w' does not work, so clean up before...
        if os.path.exists(filename):
            os.remove(filename)
            
        h5f = h5io.datastore.DataStore(filename, 
                                       'Test file for: test_h5io.py',
                                       mode='a')
        
        self.assertIsInstance(h5f, h5io.datastore.DataStore)
        
        # All nodes created?
        for n in h5f._nodes:
            self.assertTrue(n in h5f.root._v_children)
        
        # 19 rows in DataType table?
        self.assertEquals(len(h5f.DataType), 19)
        
        h5f.close()
        
        return h5f
        
        
    def test_reopen_datastore(self):
        #global h5f
        #pdb.set_trace()
        # Create the file
        h5f = self.test_create_datastore()
        
        h5f.open()
        h5f.root._v_attrs['Test_attr'] = 'Test'
        h5f.close()
        
        # now reopen!
        filename = os.path.join(h5_file_path, 'test1.h5')
        h5f_2 = h5io.datastore.DataStore(filename, 
                                         'Test file for: test_h5io.py',
                                         mode='a')
        
        self.assertIsInstance(h5f_2, h5io.datastore.DataStore)
        
        # All nodes created?
        for n in h5f_2._nodes:
            self.assertTrue(n in h5f_2.root._v_children)
        
        # 19 rows in DataType table?
        self.assertEquals(len(h5f_2.DataType), 19)
        
        # has test attribute?
        self.assertEquals(h5f_2.root._v_attrs['Test_attr'], 'Test')
        
        h5f_2.close()
        
        
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
