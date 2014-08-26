#!/usr/bin/env python
import os
import inspect
import sys
import imp

module_path = os.path.dirname(os.path.abspath(
                              inspect.getfile(inspect.currentframe())))
settings_file = os.path.join(module_path, 'settings.xml')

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
        
        lookin_paths = [module_path,os.path.join(module_path,'scripts')]
                        
        fp, pathname, description = imp.find_module(script_name, lookin_paths)
    
        try:
            module = imp.load_module(script_name, fp, pathname, description)
        finally:
            # Since we may exit via an exception, close fp explicitly.
            if fp:
                fp.close()
        
        module.main(*argv)
        
        
        #if not argv[0].endswith('.py'):
        #    argv[0] += '.py'
        #
        #if not os.path.exists(argv[0]):
        #    argv[0] = os.path.join(module_path,'scripts',argv[0])
        #
        #if not os.path.exists(argv[0]):
        #    raise ValueError('The command ({0}) is not recognized.'.format(argv[0]))
        #
        #os.system('python '+' '.join(argv))
        
        #script_path = os.path.join(module_path,'scripts',
        #try:
        #    
        #    os.system("script2.py 1")
        