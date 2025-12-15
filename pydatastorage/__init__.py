from lxml import etree
import os
import sys
import shutil
import glob
import pdb
import importlib.util

"""
Workflow:

Read XML
Parse root information in <datastorage> tag
- this includes h5filename, h5filetitle, station information (through plugin?)
- open or create the file, and add the station info if not present

Find and parse <datasets> tag
Loop through sublevel <ERTTimeLapse>, <TimeLapse> and <TimeSeries> tags (extensible hrough plugins)
Parse dataset specific tags:
- <name>, <description>, <timeepoch>, <timeunit>
- open or create dataset in file, by instatiating appropriate class, add attributes to group id non-existing
- pass this class to parser-plugin, along parser tags
- loop for each parser
- parse and add <instrument> information to dataset



MATLAB will read ZLIB compressed files...  https://www.mail-archive.com/pytables-users@lists.sourceforge.net/msg02765.html


"""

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


def run_auto_process(deffile=None, dry_run=False):
    from . import config
    from . import tag_processors
    
    # iterate over xml files in the xmldefdir
    print('-'*80)
    
    deffiles = []
    
    if not deffile:
        deffiles = glob.iglob(os.path.join(config.SETTINGS.paths.xmldefdir, '*.xml'))
    elif isinstance(deffile, str):
        deffiles = glob.iglob(os.path.join(config.SETTINGS.paths.xmldefdir, deffile))
    else:
        try:
            deffiles = [os.path.join(config.SETTINGS.paths.xmldefdir, f) for f in deffile]
        except:
            pass
  
    for fname in deffiles:
        print(fname)
        # read xml file
        myxml = etree.parse(fname)
        xmlroot = myxml.getroot()
        try:
            dsp = tag_processors.DataStorageTagProcessor(xmlroot, SETTINGS=config.SETTINGS)
        except NotImplementedError as e:
            print("!!! Exception Caught: {0}".format(e))
            
            
        print('-'*80)
 

def setup_project(path):
    """Create a new project in the path specified"""
        
    template_path = os.path.join(module_path(), 'template_project')
    shutil.copytree(template_path, path, symlinks=False, ignore=None)
    
    for root, dirs, files in os.walk(path):  
        for this in dirs:  
            os.chmod(os.path.join(root, this), 0o777)
        for this in files:
            os.chmod(os.path.join(root, this), 0o777)
    
    # update setting.xml file
    xml_filename = os.path.join(path, 'settings.xml')
    #import xml.etree.ElementTree as ET
    
    from lxml import etree

    parser = etree.XMLParser(remove_comments=False)
    tree = etree.parse(xml_filename, parser=parser)
    
    #tree = ET.parse(xml_filename)
    root = tree.getroot()
    for paths in root.iter('paths'):
        for p in paths.iter('basedir'):
            p.text = path
    
    tree.write(xml_filename, encoding="UTF-8", xml_declaration=True)
        

def run_script(script_name, project_path, args):
    """
    Discover and run a script by name.
    Looks in user project scripts/ folder first, then built-in package scripts/.
    """
    # 1. User project scripts folder
    user_scripts_path = os.path.join(project_path, 'scripts', f'{script_name}.py')
    if os.path.isfile(user_scripts_path):
        spec = importlib.util.spec_from_file_location(f"scripts.{script_name}", user_scripts_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if hasattr(module, "main"):
            module.main(*args)
        else:
            print(f"Script '{script_name}' does not have a main() function.")
        return

    # 2. Built-in package scripts folder
    package_dir = os.path.dirname(__file__)
    builtin_scripts_path = os.path.join(package_dir, 'scripts', f'{script_name}.py')
    if os.path.isfile(builtin_scripts_path):
        spec = importlib.util.spec_from_file_location(f"pydatastorage.scripts.{script_name}", builtin_scripts_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if hasattr(module, "main"):
            module.main(*args)
        else:
            print(f"Built-in script '{script_name}' does not have a main() function.")
        return

    print(f"Script '{script_name}' not found in user or built-in scripts folders.")


def list_scripts(project_path):
    """
    List available scripts in user project and built-in scripts folders.
    """
    scripts = set()
    # User scripts
    user_scripts_dir = os.path.join(project_path, 'scripts')
    if os.path.isdir(user_scripts_dir):
        for fname in os.listdir(user_scripts_dir):
            if fname.endswith('.py') and not fname.startswith('_'):
                scripts.add(fname[:-3])
    # Built-in scripts
    package_dir = os.path.dirname(__file__)
    builtin_scripts_dir = os.path.join(package_dir, 'scripts')
    if os.path.isdir(builtin_scripts_dir):
        for fname in os.listdir(builtin_scripts_dir):
            if fname.endswith('.py') and not fname.startswith('_'):
                scripts.add(fname[:-3])
    return sorted(scripts)    