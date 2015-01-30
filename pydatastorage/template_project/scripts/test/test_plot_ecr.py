from __future__ import absolute_import
import unittest
import os
import os.path
import sys
import pdb
import datetime as dt
import dateutil.parser
import matplotlib as mpl
import numpy as np

try:
    import plot_ecr_data
except ImportError:
    from .. import plot_ecr_data

import pydatastorage.h5io as h5io
    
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
    
class TimeFunctionsTestCase(unittest.TestCase):
    """Tests for some new module or class etc."""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_ensure_datetime(self):
        """Testing function to ensure input is converted to datetime"""
        is_date = [True, False, True, False]
        tz_info = [None, None, dateutil.tz.tzutc(), dateutil.tz.tzutc()]
        expected = [dt.date(2000,1,1),
                    dt.datetime(2000,1,1,0,0,0),
                    dt.date(2000,1,1),
                    dt.datetime(2000,1,1,0,0,0,0,dateutil.tz.tzutc())]
        
        values = ['2000-01-01',
                  '2000-01-01 00:00:00',
                  mpl.dates.date2num(dt.datetime(2000,1,1,0,0,0)),
                  '2000-01-01 00:00:00+00:00']
        
        for iv, v in enumerate(values):
            result = plot_ecr_data.ensure_datetime(v, is_date[iv], tz_info[iv])
            self.assertEquals(result, expected[iv])
            
    def test_period2lim(self):
        """Is period converted correctly to list of datetime/date objects?"""
        dates = ['2000-01-01',
                 '2000-01-01 00:00:00',
                 mpl.dates.date2num(dt.datetime(2000,1,1,0,0,0)),
                 '2000-01-01 00:00:00+00:00']
        
        years = [1,2,3,-1]
        months = [1,2,3,-1]
        weeks = [1,2,3,-1]
        
        # Test years
        expected = [plot_ecr_data.ensure_datetime('2001-01-01', is_date=True),
                    plot_ecr_data.ensure_datetime('2002-01-01', is_date=True),
                    plot_ecr_data.ensure_datetime('2003-01-01', is_date=True),
                    plot_ecr_data.ensure_datetime('1999-01-01', is_date=True)]
        
        for ix in range(len(dates)):
            lim = plot_ecr_data.period2lim(start=dates[ix], 
                                           years=years[ix],
                                           is_date=True)
            
            elim = [plot_ecr_data.ensure_datetime(dates[ix], is_date=True),
                    expected[ix]]
            elim = sorted(elim)
            
            self.assertEquals(lim[0], elim[0])
            self.assertEquals(lim[1], elim[1])
        
        # Test months
        expected = [plot_ecr_data.ensure_datetime('2000-02-01', is_date=True),
                    plot_ecr_data.ensure_datetime('2000-03-01', is_date=True),
                    plot_ecr_data.ensure_datetime('2000-04-01', is_date=True),
                    plot_ecr_data.ensure_datetime('1999-12-01', is_date=True)]
        
        for ix in range(len(dates)):
            lim = plot_ecr_data.period2lim(start=dates[ix], 
                                           months=months[ix],
                                           is_date=True)
            
            elim = [plot_ecr_data.ensure_datetime(dates[ix], is_date=True),
                    expected[ix]]
            elim = sorted(elim)
            
            self.assertEquals(lim[0], elim[0])
            self.assertEquals(lim[1], elim[1])

        # Test weeks
        expected = [plot_ecr_data.ensure_datetime('2000-01-08', is_date=True),
                    plot_ecr_data.ensure_datetime('2000-01-15', is_date=True),
                    plot_ecr_data.ensure_datetime('2000-01-22', is_date=True),
                    plot_ecr_data.ensure_datetime('1999-12-25', is_date=True)]
        
        for ix in range(len(dates)):
            lim = plot_ecr_data.period2lim(start=dates[ix], 
                                           weeks=weeks[ix],
                                           is_date=True)
            
            elim = [plot_ecr_data.ensure_datetime(dates[ix], is_date=True),
                    expected[ix]]
            elim = sorted(elim)
            
            self.assertEquals(lim[0], elim[0])
            self.assertEquals(lim[1], elim[1])
            
    def test_timestamp_limits(self):
        filename = 'ILU-ERT-01.h5'
        dstore = h5io.datastore.DataStore(os.path.join(data_path, filename))
        dataset = dstore.DataSets.ERT_data
        
        start = dt.datetime(2002,1,1,tzinfo=dateutil.tz.tzutc())
        
        lim = plot_ecr_data.period2lim(start=start, 
                                       weeks=1,
                                       is_date=False)
        
        ts_lim = plot_ecr_data.timestamp_limits(lim, dataset=dataset)
        
        epoch = dt.datetime(2000,1,1,tzinfo=dateutil.tz.tzutc())
        expected = [(d-epoch).days*24*3600 for d in lim]
        
        self.assertItemsEqual(ts_lim, expected)
        
        
            
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
