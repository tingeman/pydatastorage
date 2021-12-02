#!/usr/bin/env python
import os
import sys
import imp
import argparse

try:
    import ipdb as pdb
except:
    import pdb
    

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
    

settings_file = os.path.join(module_path(), 'settings.xml')

if __name__ == "__main__":
    os.environ.setdefault("PYDATASTORAGE_SETTINGS_FILE", settings_file)

    # Do the import of pydatastorage here, because only now, we have
    # the environment variable setup.
    import pydatastorage
    
    description = """Launch script for pydatastorage functionality, including
    automatic processing and storage of data in database files, and additional
    functionality in plugin scripts."""
    
    parser = argparse.ArgumentParser(description=description)
    
    parser.add_argument('-a', '--auto_process', action='store_true',
                        help='Automatically process and store all data from new datafiles')
    parser.add_argument('-d', '--dry_run', action='store_true',
                        help='Process files without actually storing data to database files. [NOT YET IMPLEMENTED]')
    parser.add_argument('-n', '--new_project', default=None, type=str, metavar='<path>',
                        dest='project_path',
                        help='Set up a new datastorage project at the path specified.')
    parser.add_argument('-c', '--call', default=None, type=str, metavar='<script name>',
                        help='Call the specified script. Additional arguments will be passed transparently to the script.')
                        
    args, unknownargs = parser.parse_known_args()
    
    
    if len(sys.argv) == 1:
        # if no arguments are passed, print the help text
        parser.print_help()
    elif args.dry_run:
        # currently raise exception, if dry_run is invoked...
        raise NotImplementedError('The dry run option is currently not implemented. Not passed on to parsers...!')
        # remove elif clause when option is implemented. Will be handled by auto_process.
    elif args.project_path is not None:
        # set up new project, if path is specified
        pydatastorage.setup_project(args.project_path)
    elif args.auto_process:
        # do the actual processing
        pydatastorage.run_auto_process(dry_run=args.dry_run)
    elif args.call is not None:
        # find and call plugin script
        
        script_name = args.call
        lookin_paths = [module_path(),os.path.join(module_path(),'scripts')]
                        
        fp, pathname, description = imp.find_module(script_name, lookin_paths)
    
        try:
            module = imp.load_module(script_name, fp, pathname, description)
        finally:
            # Since we may exit via an exception, close fp explicitly.
            if fp:
                fp.close()
        
        module.main(*unknownargs)

    