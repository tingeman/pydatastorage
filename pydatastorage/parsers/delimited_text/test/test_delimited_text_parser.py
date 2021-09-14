import unittest
import os
import os.path
import sys
from lxml import etree
import pdb

from pydatastorage import config
from pydatastorage import tag_processors

from ... import delimited_text
import importlib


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
        if not isinstance(s, str):
            encoding = sys.getfilesystemencoding()
            s = str(s, encoding)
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
    settings_file = os.path.join(module_path(), 'settings.xml')
    d = dict()
    d['settings'] = dict()
    d['settings']['paths'] = dict()
    d['settings']['paths']['datadir'] = data_path
    element = config.dict_to_etree(d)
    
    et = etree.ElementTree(element=element)
    et.write(settings_file, encoding="UTF-8", 
             xml_declaration=True, method="xml")
    
    #with etree.xmlfile(settings_file, encoding='utf-8') as xf:
    #    xf.write_declaration(standalone=True)
    #    xf.write(et)
        
    #et.write(settings_file, encoding="UTF-8", 
    #         xml_declaration=True, method="xml")
    
    os.environ.setdefault("PYDATASTORAGE_SETTINGS_FILE", settings_file)
    importlib.reload(config)
    
def tearDownModule(*args, **kwargs):
    pass
    

# -----------------------------------------------------------------------------
# Test cases
# -----------------------------------------------------------------------------

class DelimTextParserTestCase(unittest.TestCase):
    """Tests for delimited_text parser"""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_delim_text_parser(self):
        """Test delimited_text parser function."""
        
        myxml = etree.parse(os.path.join(data_path,'data1.xml'))
        xmlroot = myxml.getroot()
        dsp = tag_processors.DataStorageTagProcessor(xmlroot, SETTINGS=config.SETTINGS)
        
    def test_delim_text_parser_campbell(self):
        """Test delimited_text parser with Campbell logger data."""
        
        myxml = etree.parse(os.path.join(data_path,'KAN2005-01_test.xml'))
        xmlroot = myxml.getroot()
        dsp = tag_processors.DataStorageTagProcessor(xmlroot, SETTINGS=config.SETTINGS)
        
    
class FunctionsTestCase(unittest.TestCase):
    """Tests for utility functions"""
    
    def setUp(self):
        pass
        
    def tearDown(self):
        pass
    
    def test_parse_string_list(self):
        """Test parse_string_list function."""
        
        func = delimited_text.parse_string_list
        
        case_list = [
            {'arg': "[abc]",
             'expected': ["abc"]},
            {'arg': "['abc']",
             'expected': ["abc"]},
            {'arg': " [abc] ",
             'expected': ["abc"]},
            {'arg': "[abc, def, 1, 2]",
             'expected': ["abc","def","1","2"]},
            {'arg': "[]",
             'expected': []},
            #{'arg': " [abc] ",
            # 'expected': ["abc"]},
            #{'arg': " [abc] ",
            # 'expected': ["abc"]},
            ]
        
        for c in case_list:
            self.assertEqual(func(c['arg']), c['expected'])

        with self.assertRaisesRegex(ValueError, 'not a list'):
            result = func('abc')
        
        with self.assertRaisesRegex(ValueError, 'not a string'):
            result = func(123)
            
        with self.assertRaisesRegex(ValueError, 'not a list'):
            result = func("m[abc, def, 1, 2]")
        
        with self.assertRaisesRegex(ValueError, 'not a list'):
            result = func("[abc, def, 1, 2]m")
            
            
    def test_convert_to_number(self):
        """Test convert_to_number function."""
        
        func = delimited_text.convert_to_number
        
        case_list = [
            {'args': ["123"],
             'expected': 123},
            {'args': ["123.1"],
             'expected': 123.1},
            {'args': ["123,1",","],
             'expected': 123.1},
            {'args': [["123","345","567.8"]],
             'expected': [123,345,567.8]},
            {'args': ["abc"],
             'expected': "abc"},
            {'args': [["abc","345","567.8"]],
             'expected': ["abc",345,567.8]},
            {'args': [["abc","345","567.8m"]],
             'expected': ["abc",345,"567.8m"]},
            ]
        
        for c in case_list:
            self.assertEqual(func(*c['args']), c['expected'])

    def test_strip_quotes(self):
        """Test strip_quotes function."""
        
        func = delimited_text.strip_quotes
        
        case_list = [
            {'arg': "123",
             'expected': "123"},
            {'arg': "'123'",
             'expected': "123"},
            {'arg': ["'123'", "234"],
             'expected': ["123", "234"]}, 
            {'arg': ["a'123'", "234"],
             'expected': ["a'123'", "234"]},
            {'arg': "'123\"",
             'expected': "'123\""},
            ]
        
        for c in case_list:
            self.assertEqual(func(c['arg']), c['expected'])


    
# -----------------------------------------------------------------------------
# Running the tests
# -----------------------------------------------------------------------------

if __name__ == '__main__':
    unittest.main()
