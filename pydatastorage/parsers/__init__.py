import sys
import os
import glob
import importlib.util
import datetime
import dateutil
import pdb

from pydatastorage import config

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
    

def get_parser(parser_name, parser_paths=[]):
    """Imports the parser, if it is present in the parser dir.
    
    Parser modules should have a parse function so the calls would 
    be along the lines:
    
    import parsers
    parser = parsers.get_parser('myparser')
    result = parser.parse(*args, **kwargs)
    
    result, args and kwargs depend on the specific use case.
    
    """
    #if parser_name + ".py" not in os.listdir(parser_path) and \
    #        parser_name not in os.listdir(parser_path):
    #    exception_str = 'Parser with the name "{0}" not found in parser dir ({1})'
    #    raise ValueError(exception_str.format(parser_name, parser_path))

    # If any of the following calls raises an exception,
    # there's a problem we can't handle -- let the caller handle it.

    lookin_paths = [module_path()]
    lookin_paths.extend(parser_paths)

    # Use importlib.util to dynamically load the module
    # First try to find it as a package (directory with __init__.py)
    # then as a module file (.py)
    spec = None
    
    for path in lookin_paths:
        # Try package first (directory with __init__.py)
        package_init = os.path.join(path, parser_name, '__init__.py')
        if os.path.isfile(package_init):
            spec = importlib.util.spec_from_file_location(
                parser_name,
                package_init,
                submodule_search_locations=[os.path.join(path, parser_name)]
            )
            break
        
        # Try module file (.py)
        module_file = os.path.join(path, parser_name + '.py')
        if os.path.isfile(module_file):
            spec = importlib.util.spec_from_file_location(
                parser_name,
                module_file
            )
            break
    
    if spec is None or spec.loader is None:
        raise ModuleNotFoundError(f"Parser '{parser_name}' not found in {lookin_paths}")
    
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    return module.Parser


class BaseParser(object):
    name = "BaseParser"
    def __init__(self, file_pattern_list=[], data_path='', h5datastore=None, h5dataset=None, SETTINGS=None):
        self.file_pattern_list = file_pattern_list
        self.data_path = config.expand_path(data_path, SETTINGS.paths)
        self.h5datastore = h5datastore
        self.h5dataset = h5dataset
        self.h5file = h5dataset.h5file
        
        self.file_list = []
        for f in file_pattern_list:
            self.file_list.extend(
                    [f for f in glob.iglob(os.path.join(self.data_path,f))])
        
        self.timeepoch = dateutil.parser.parse(h5dataset.group._v_attrs['timeepoch'])
        self.timeunit = h5dataset.group._v_attrs['timeunit']
        self.is_tz_aware = bool(self.timeepoch.tzinfo)
    
    def parse(self, **kwargs):
        """parser method which is called when invoking parser."""
        
        # Handle any keyword arguments passed
        # if they are not removed from kwargs, they will be passed
        # on to the parse_file_method
        
        for filename in self.file_list:
            self.parse_file(filename, **kwargs)
        
        return True # If parsing of files were successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        """This method should read and process data passed in the filename
        argument. The filename argument is the full path and filename of the file.
        
        This method is meant to be implemented in the subclass.
        """
        raise NotImplementedError()