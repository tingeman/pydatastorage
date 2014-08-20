from lxml import etree
import os
import inspect
import glob
import pdb

import config
import tag_processors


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

settings_path = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
settings_file = os.path.join(settings_path, 'settings.xml')

def run_auto_process(deffile=None):
    config.get_settings(settings_path, settings_file)
    # iterate over xml files in the xmldefdir
    print '-'*80
    
    deffiles = []
    
    if not deffile:
        deffiles = glob.iglob(os.path.join(config.SETTINGS.paths.xmldefdir, '*.xml'))
    elif isinstance(deffile, (str, unicode)):
        deffiles = glob.iglob(os.path.join(config.SETTINGS.paths.xmldefdir, deffile))
    else:
        try:
            deffiles = [os.path.join(config.SETTINGS.paths.xmldefdir, f) for f in deffile]
        except:
            pass
        
    pdb.set_trace()
    
    for fname in deffiles:
        print fname
        # read xml file
        myxml = etree.parse(fname)
        xmlroot = myxml.getroot()
        try:
            dsp = tag_processors.DataStorageTagProcessor(xmlroot, SETTINGS=config.SETTINGS)
        except NotImplementedError as e:
            print "!!! Exception Caught: {0}".format(e)
            
            
        print '-'*80
 
    