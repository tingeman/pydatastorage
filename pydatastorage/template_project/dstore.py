#!/usr/bin/env python
import os
import sys
import imp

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
    

settings_file = os.path.join(module_path(), 'settings.xml')

if __name__ == "__main__":
    os.environ.setdefault("PYDATASTORAGE_SETTINGS_FILE", settings_file)

    # Do the import of pydatastorage here, because only now, we have
    # the environment variable setup.
    import pydatastorage
    
    if 'auto_process' in sys.argv:
        pydatastorage.run_auto_process()
    else:
        argv = sys.argv
        argv.pop(0) # remove
        
        script_name = argv.pop(0)
        
        lookin_paths = [module_path(),os.path.join(module_path(),'scripts')]
                        
        fp, pathname, description = imp.find_module(script_name, lookin_paths)
    
        try:
            module = imp.load_module(script_name, fp, pathname, description)
        finally:
            # Since we may exit via an exception, close fp explicitly.
            if fp:
                fp.close()
        
        module.main(*argv)

        