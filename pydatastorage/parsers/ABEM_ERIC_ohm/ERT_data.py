import sys
import numpy as np
import re
import os.path
import datetime as dt
import dateutil
import sqlite3
from lxml import objectify, etree
from tables import *
from matplotlib.dates import num2date, drange
import zipfile

import warnings
import pdb

from pydatastorage import config

def remove_comments(line, sep):
    for s in sep:
        line = line.split(s)[0]
    return line.strip()


def split_comments(line, sep):
    l = re.split('[{0}]'.format(sep), line, 1)
    if len(l) == 1:
        return l[0], ''
    else:
        return l[0], l[1]


class ERTdata():

    def __init__(self,
                 eWPfile=None, eZfile=None,
                 config_path=None, 
                 SRID='EPSG:4400'):
        """Initialize the class by reading the specified files.
        SRID 'EPSG:4400' is a cartesian coordinate system, which is not
        directly linked to any projection.

        """

        names =   ['enum', 'UTMX', 'UTMY', 'X', 'Y', 'Z']
        formats = ['i8', 'f8', 'f8', 'f8', 'f8', 'f8']
        self.elec_dtype = zip(names,formats)
        #self.elec_dtype = dict(names = names, formats=formats)
        #self.electrodes = None

        names =   ['C1','C2','P1','P2','R','err','I','V','Stacks']
        formats = ['f8','f8','f8','f8','f8','f8','f8','f8','i4']
        self.data_dtype = zip(names,formats)
        #self.data_dtype = dict(names = names, formats=formats)
        self.data = []

        # initialize instance variables
        self.name = ""
        self.SRID = SRID
        self.start_time = []
        self.end_time = []
        self.electrodes = np.array([], dtype=self.elec_dtype)
        #self.data = np.array([], dtype=self.data_dtype)

        # If config_path is given, prepend it to the file names
        if config_path:
            eWPfile = os.path.join(config_path, eWPfile)
        if config_path:
            eZfile = os.path.join(config_path, eZfile)
        
        # read the files
        if eWPfile is not None and os.path.exists(eWPfile):
            self.read_eWP(eWPfile)
        if eZfile is not None and os.path.exists(eZfile):
            self.read_eZ(eZfile)

    def __repr__(self):
        """Return a string representation of the object.

        Should expand to also include information about what type of data is
        available, resistivity, IP, configuration type etc.

        """

        # get the number of electrodes
        if self.electrodes is not None:
            nelec = self.electrodes.shape[0]
        else:
            nelec = 0

        # get the number of data points
        ndat = 0
        if self.data:
            for d in self.data:
                ndat += d.shape[0]
        
        repr = '<ERT data set, {0} electrodes, {1} data points in {2} sequences'
        repr = repr.format(nelec, ndat, len(self.data))
        if self.name:
            repr += ', Name: {0}>'.format(self.name)
            return repr
        else:
            return repr + '>'

    def xyz2eid(self, x, y=None, z=None):
        
        ix = (self.electrodes['X']==x)
        
        if y is not None:
            ix = ix & (self.electrodes['Y']==y)
        
        if z is not None:
            ix = ix & (self.electrodes['Z']==z)
        
        enum = self.electrodes['enum'][ix]
        if len(enum) == 0:
            return None
        else:
            return enum[0]

    def iter_electrodes(self):
        """Iterate over the electrodes registered."""
        for e in self.electrodes:
            yield e

    def iter_data(self, sequence=None):
        """Iterate over the data points registered.
        
        Parameters
        ----------
        sequence : None, int or iterable (default None)
           Specifies which sequences to include in the iteration. If None, all
           sequences will be included. If an integer or list of integers is 
           passed, elements will be treated as indices of the sequences to 
           include in iteration.
        """
        if sequence is None:
            sequence = range(len(self.data))
        
        if not hasattr(sequence, '__iter__'):
            sequence = [sequence]
        
        for sn in sequence:
            for e in self.data[sn]:
                yield e
                
    def read_eWP(self, eWPfile):
        """Read Aarhus Workbench eWP (Waypoint file), and insert values in
        self.coordsXYZ array.

        For now, any preexisting content in this array is discarded.

        Consider changing code to expand the existing array with new data
        when appropriate.

        eWPfile can be a filename string or an open File-like object (e.g. 
        StringIO instance will also work).
        
        """
        #print 'In read_eWP: {0}'.format(eWPfile)
        eWP = np.loadtxt(eWPfile, comments='#', skiprows=1)
        ndat = eWP.shape[0]

        if len(self.electrodes) == 0:
             self.electrodes = np.ma.masked_all(ndat,
                    dtype=[('enum','i8'),('UTMX','f8'),('UTMY','f8'),
                           ('X','f8'),('Y','f8'),('Z','f8')])
        
        if ndat != self.electrodes.shape[0]:
            raise ValueError('The shape of the data read from the eWP '
                             'file does not mach existing array.')

        self.electrodes['enum'] = eWP[:,0]
        self.electrodes['UTMX'] = eWP[:,1]
        self.electrodes['UTMY'] = eWP[:,2]


    def read_eZ(self, eZfile):
        """Read Aarhus Workbench eZ (topography file), and insert values in
        self.coordsXYZ array.

        For now, Z coordinates are just inserted in the array.

        The file format does not require Z points to be at the electrode
        positions, although it is often the case. The code should implement
        an interpolation scheme to find the Z coordinate of the electrodes.

        But what to do then when we have a 3D arrangement of electrodes?
        Maybe it is not a problem, because the eZ file is only for 2D profiles?

        
        eZfile can be a filename string or an open File-like object (e.g. 
        StringIO instance will also work).
        """

        #print 'In read_eZ: {0}'.format(eZfile)
        
        if isinstance(eZfile, (str, unicode)):
            fh = open(eZfile, 'r')
        else:
            fh = file
            
        try:
            comment = fh.readline()
            x_type = int(remove_comments(fh.readline(), '#'))

            if x_type == 1:
                # the distances are horizontal distances
                pass
            if x_type == 0:
                # the distances are along ground surface
                pass
            
            tmp = fh.readline()
            ndat = int(remove_comments(tmp, '#'))

            if len(self.electrodes) == 0:
                self.electrodes = np.ma.masked_all(ndat,
                    dtype=[('enum','i8'),('UTMX','f8'),('UTMY','f8'),
                           ('X','f8'),('Y','f8'),('Z','f8')])
            
            if ndat != self.electrodes.shape[0]:
                raise ValueError('The shape of the data read from the eZ '
                                 'file does not mach existing array.')

            # for now just put the data in the coordsXYZ array
            for n in xrange(ndat):
                tmp = remove_comments(fh.readline(), '#')
                self.electrodes['Z'][n] = map(float,
                                              re.split('[\s,;]+', tmp))[1]
        finally:
            fh.close()

        warnings.warn("read_eZ: Z data are assumed coincident with electrode "
                      "positions")


# Solution for filtering out illegal unicode characters from XML
# From http://stackoverflow.com/questions/1707890/fast-way-to-filter-illegal-xml-unicode-chars-in-python
_illegal_unichrs = [(0x00, 0x08), (0x0B, 0x0C), (0x0E, 0x1F),
                    (0x7F, 0x84), (0x86, 0x9F),
                    (0xFDD0, 0xFDDF), (0xFFFE, 0xFFFF)]

if sys.maxunicode >= 0x10000:  # not narrow build
        _illegal_unichrs.extend([(0x1FFFE, 0x1FFFF), (0x2FFFE, 0x2FFFF),
                                 (0x3FFFE, 0x3FFFF), (0x4FFFE, 0x4FFFF),
                                 (0x5FFFE, 0x5FFFF), (0x6FFFE, 0x6FFFF),
                                 (0x7FFFE, 0x7FFFF), (0x8FFFE, 0x8FFFF),
                                 (0x9FFFE, 0x9FFFF), (0xAFFFE, 0xAFFFF),
                                 (0xBFFFE, 0xBFFFF), (0xCFFFE, 0xCFFFF),
                                 (0xDFFFE, 0xDFFFF), (0xEFFFE, 0xEFFFF),
                                 (0xFFFFE, 0xFFFFF), (0x10FFFE, 0x10FFFF)])

_illegal_ranges = ["%s-%s" % (unichr(low), unichr(high))
                   for (low, high) in _illegal_unichrs]

_illegal_xml_chars_RE = re.compile(u'[%s]' % u''.join(_illegal_ranges))



class OHM_file(ERTdata):

    def __init__(self, file, 
                 log_file=None,
                 eWPfile=None, eZfile=None,
                 config_path=None, 
                 SRID='EPSG:4400'):
        
        self.status = 'empty'
        
        if isinstance(file, (str, unicode)):
            filename = file
        else:
            try:
                filename = file.name
            except:
                filename = ''
        
        fpath, fname = os.path.split(filename)
        bname,fext = os.path.splitext(fname)

        # If no specific path is given for config files, assume same directory
        # as data file
        if not config_path:
            config_path = fpath
        
        # If eWPfile is not a file-like object...
        if eWPfile is None or isinstance(eWPfile, (str, unicode)):
            # if specific eWP file name is not given
            # assume same base name as data file
            if eWPfile is None and bname != '':
                eWPfile = os.path.join(config_path,bname+'.eWP')
            # if specific eWP file name IS given, but hold no
            # directory information, add the config_path.
            if not os.path.dirname(eWPfile):
                eWPfile = os.path.join(config_path, eWPfile)

        # If eZfile is not a file-like object...
        if eZfile is None or isinstance(eZfile, (str, unicode)):
            # if specific eZ file name is not given
            # assume same base name as data file
            if eZfile is None and bname != '':
                eZfile = os.path.join(config_path,bname+'.eZ')
            # if specific eZ file name IS given, but hold no
            # directory information, add the config_path.
            if not os.path.dirname(eZfile):
                eZfile = os.path.join(config_path, eZfile)

        # Initialize electrode data
        ERTdata.__init__(self, eWPfile=eWPfile, eZfile=eZfile,
                         config_path=config_path,
                         SRID=SRID)
        
        # Set instance file properties
        self.fullfile = filename
        self.filename = fname
        self.filepath = fpath
        self.config_path = config_path
        
        self.org_file = []
        self.adr_file = []
        
        # read the OHM file data
        try:
            self.read_ohm_file(file)
            self.status = 'ok'
        except IOError:
            self.status = 'incomplete'
        
        # read the accompanying log file
        if log_file is None:
            log_file = os.path.join(fpath,bname+'.log')
        
        try:
            self.read_ohm_log_file(log_file)
            if not self.status == 'incomplete': 
                self.status = 'ok'
        except IOError:
            self.log = config.AttrDict()
            self.status = 'incomplete'

        # The OHM file may contain data from several configurations...
        if len(self.ORG_filename) > 1:
           # pdb.set_trace()
           # raise NotImplementedError('Handling of multiple protocols in '
           #                           'OHM-file is not implemented!')
           pass

        
        # read the org file, if possible.
        for org_name in self.ORG_filename:
            try:
                org_file = ESorg(os.path.join(self.config_path, org_name))
            except:
                org_file = None
            
            # read the adr file, if possible.            
            try:
                adr_file = ESadr(os.path.join(self.config_path, 
                                              org_file.adr_file))
            except:
                adr_file = None
            
            # add the information to self.
            self.org_file.append(org_file)
            self.adr_file.append(adr_file)

        # This method adds electrode X locations in profile coordinates
        # to the self.electrodes array.
        self.update_electrodes()

        self.name = '+'.join(self.protocol_name)
        
        
    def get_parameters(self, param_list=None):
        """Return the settings of the instrument/eric setup as stored in the
        accompanying .log file.
        
        Parameters
        ----------
        param_list : list of strings or string or None (default None)
            A single string or a list of strings that are keys into the 
            log-dict created from the accompanying log-file. The method will
            search all levels of children to find the tag/key (which must be
            unique).
        
        Returns
        -------
        cfg : dict
            a dictionary with the specified parameter names as keys and the 
            corresponding log-file content as values.
        
        """
        
        # allow for param_list to be just the name
        # of a single parameter.
        if isinstance(param_list, (str, unicode)):
            param_list = [param_list]
        
        # lookup table for current keys in ohm log file (in Amps)
        current = {1 : 0.001, 
                   2 : 0.002, 
                   3 : 0.005, 
                   4 : 0.01, 
                   5 : 0.02, 
                   6 : 0.05, 
                   7 : 0.1, 
                   8 : 0.2, 
                   9 : 0.5, 
                   10 : 1.0}
        
        # Define parameter sets for different instrument modes
        params = ['Mode', 'InstrumentSN', 
                  'TakeOutSpacing', 'TXshiftX','TXshiftY']
        params_R = ['MinI','MaxI','MinItest',
                    'MinCycles', 'MaxCycles', 'VarCoefLimit',
                    'Rdelay', 'Rtime', 'Btime']
        params_IP = ['MinI','MaxI','MinItest',
                     'MinCycles', 'MaxCycles', 'VarCoefLimit',
                     'ipRdelay', 'ipRtime', 'Btime', 
                     'IPdelay', 'IPwindows', 'IPtime']
        
        params_all = ['TakeOutSpacing', 'TXshiftX','TXshiftY',
                      'MinI','MaxI','MinItest',
                      'MinCycles', 'MaxCycles', 'VarCoefLimit',
                      'Mode',
                      'Rdelay', 'Rtime', 'Btime',
                      'ipRdelay', 'ipRtime', 
                      'IPdelay', 'IPwindows', 'IPtime',
                      'Vdelay', 'Vtime',
                      'InstrumentSN']
        
        # If no parameters asked for, determine parameter set based on
        # measurement mode as recorded in file
        if param_list is None:
            param_list = []
            param_list.extend(params)
            
            mode = self.log.get_any('Mode')
            if mode == '1':    # This is resistivity only
                param_list.extend(params_R)
            elif mode == '2':  # This is IP measurements
                param_list.extend(params_IP)
            else:  # We don't know what this was...
                raise ValueError('Unknown mode specification in ohm file')
        
        # Add parameters to a dict
        cfg = dict()
        for p in param_list:
            try:
                val = self.log.get_any(p)
            except KeyError:
                val = None
            
            if p in ['MinI','MaxI','MinItest']:
                # handle encoding of currents
                val = current[int(val)]
            else:
                try:
                    # convert strings to floats if possible
                    val = float(val)
                except:
                    if (not isinstance(val, (str, unicode)) and 
                            hasattr(val, '__iter__')):
                        # this is most likely a list of numbers
                        # try to convert each element to float
                        for ix in xrange(len(val)):
                            try:
                                val[ix] = float(val[ix])
                            except:
                                pass
            
                if ('time' in p or 'delay' in p):
                    # Times should be converted to SI unit 'seconds'
                    if hasattr(val, '__iter__'):
                        # this is most likely a list of numbers,
                        # convert each element
                        for ix in xrange(len(val)):
                            val[ix] = val[ix]/1000
                    else:
                        val = val/1000
            
            #  add the key,value pair to dict
            cfg[p] = val
        
        # If we asked for InstrumentSN, parse it from the Status text
        if 'InstrumentSN' in cfg:
            m = re.search('Instrument id: #([0-9]*)', self.log.Status)
            if m is not None:
                cfg['InstrumentSN'] = m.group(m.lastindex)
        
        return cfg
        
    def read_ohm_file(self, file):
        """Parse ERIC OHM file, which contains resistivity/IP measurements
        collected with ABEM terrameters in remote setup.

        """
        
        if isinstance(file, (str, unicode)):
            f = open(file, 'r')
        else:
            f = file
            
        try:
            STATUS = "Reading header"
            
            # skip first line, which is blank
            s = f.readline()

            # Parse first station coordinate
            s = f.readline()
            # Handle it here, if we need it...

            # Line contains a time and version number, which we don't need
            s = f.readline()

            # Parse minimum electrode spacing:
            l, c = split_comments(f.readline(), '{')
            self.e_spacing = float(l)

            # Parse number of protocol files:
            l, c = split_comments(f.readline(), '{')
            self.n_protocols = int(l)

            #if self.n_protocols != 1:
            #    raise ValueError('Handling of multiple protocol files not '
            #                     'yet implemented!')

            self.protocol_name = []
            self.protocol_type = []
            self.ORG_filename = []
            self.unknown1 = []
            self.unknown2 = []
            self.n_data = []
            self.file_version = []
            
            for ix in np.arange(self.n_protocols):
                # Parse protocol name and type:
                l, c = split_comments(f.readline(), '{')
                s = l.split()
                self.protocol_name.append(s[0])
                self.protocol_type.append(int(s[1]))

                
            for pid in xrange(self.n_protocols):
                STATUS = "Reading protocol info"
                # Parse ORG-filename:
                l, c = split_comments(f.readline(), '{')
                self.ORG_filename.append(l.strip())
                #print 'ORG name: ' + l
                
                # -------------------------------------------------
                # Unsure wether this should be in the loop or not!!
                # -------------------------------------------------

                # Parse numeber of data and UNKNOWN integer!
                l, c = split_comments(f.readline(), '{')
                s = l.split()
                self.n_data.append(int(s[0]))
                self.unknown1.append(int(s[1]))
                #print 'ndat: ' + l
                
                # Parse UNKNOWN integer!
                l, c = split_comments(f.readline(), '{')
                self.unknown2.append(int(l.strip()))
                #print 'unknown2: ' + l
                
                # Parse start time and version number:
                l, c = split_comments(f.readline(), '{')
                s = l.split()
                time_string = ' '.join(s[0:2])
                start_time = dateutil.parser.parse(time_string)
                self.start_time.append(start_time)
                
                self.end_time.append(start_time) 
                # We will throw away the first end_time later, so that the list
                # position n will hold the start time for sequence n+1 = end
                # time for sequence n.
                # Last sequence will have no end time, but it will be added from
                # in the parsing of the log file.
                                                 
                self.file_version.append(' '.join(s[2:]))
                #print 'time and version: ' + l

                # Set up the dtype for the structured array
                names =   ['C1','C2','P1','P2','R','err','?err_limit?','Stacks','I','V']
                formats = ['f8','f8','f8','f8','f8','f8','f8','i4','f8','f8']
                dtype = zip(names,formats)
                #dtype = dict(names = names, formats=formats)
                
                data = []

                # loop over remaining lines in file
                ix = 1
                while ix <= self.n_data[pid]:
                    STATUS = "Reading header"
                    line = f.readline()
                    if not line: break
                    s = line.strip().split()
                    tup = tuple([float(s[0]),           # C1 x-coord
                                float(s[1]),            # C2 x-coord
                                float(s[2]),            # P1 x-coord
                                float(s[3]),            # P2 x-coord
                                float(s[4]),            # Resistance, Ohms
                                float(s[5])/100,        # Relative error 
                                                        # is it the error on R?
                                float(s[8])/1000,       # Current, Amps
                                float(s[4])*float(s[8])/1000, # Voltage, V
                                int(s[7])])             # Number of stacks    
                    data.append(tup)
                    ix += 1
                
                # Now construct the structured array with all the electrode information.
                self.data.append(np.array(data, dtype=self.data_dtype))
                
                if len(data) != self.n_data[-1]:
                    # Possibly write to a log file or print a warning
                    self.n_data[-1] = len(data) # save the correct number of data
                
            self.end_time.pop(0) # Remove the first end_time to align times
                                 # correctly.
            
        except:
            # We encountered a problem parsing the file... exit nicely.
            # Problems typically occur if the instrument/software hangs
            # so that the file is not completely written.
            pass
        finally:
            f.close()
        

    def read_ohm_log_file(self, xmlfile):
        """
        xmlfile can be an open file-like object, or a filename (full path) 
        string which will then be opened and read.
        
        
        CAVEAT:

        The ERIC log file written with the ohm file, does not observe standard
        xml syntax! It uses backslashes instead of front slashes, and for
        grouping uses end tags with trailing slashes, f.ex.:

        <Protocols>
        <NoOfProtocols> 1 <\NoOfProtocols>
        <ProtocolFile> Sc64_9 11 <\ProtocolFile>
        <Protocols\>

        Also it does not enclose all xml in a global tag!

        Furthermore the text at the end

        This needs to be rectified!

        """
        
        try:
            xml_list = xmlfile.readlines()
        except:
            if os.path.exists(xmlfile):
                with open(xmlfile, 'r') as f:
                    xml_list = f.readlines()
            else:
                # The xml file does not exist
                raise IOError('The log-file does not exist')

        for ix in xrange(len(xml_list)):
            # Remove any bad_characters

            # Solution for filtering out illegal unicode characters from XML
            # From http://stackoverflow.com/questions/1707890/fast-way-to-filter-illegal-xml-unicode-chars-in-python
            xml_list[ix] = _illegal_xml_chars_RE.sub(r'', xml_list[ix])

            # Fix tag errors
            xml_list[ix] = re.sub(r'<([A-Za-z]+)\\>', r'</\1>', xml_list[ix])
            xml_list[ix] = re.sub(r'<\\([A-Za-z]+)>', r'</\1>', xml_list[ix])

        # Find out where last tag is
        ix = len(xml_list)-1
        while re.search(r'<[A-Za-z0-9\\/]+>', xml_list[ix]) is None:
            ix -= 1

        # Adjust to keep \n together with last tag
        if xml_list[ix+1] == '\n':
            ix += 1

        # Insert missing tags to make "correct" XML
        xml_list.append('</Status>\n')
        xml_list.append('</Global>\n')

        xml_list.insert(ix+1, '<Status>')
        xml_list.insert(1, '<Global>\n')

        # parse XML:
        #self.log_xml = objectify.fromstring(''.join(xml_list))
        self.log_xml = etree.fromstring(''.join(xml_list))
        
        log_dict = config.etree_to_dict(self.log_xml)
        self.log = config.AttrDict(log_dict['Global'])
        
        # What does this do?
        #m = re.findall('\d+-\d+-\d+\s+\d+:\d+:\d+',self.log_xml.Status.pyval)
        #m = re.findall('\d+-\d+-\d+\s+\d+:\d+:\d+',self.log_dict['Global']['Status'])
        m = re.findall('\d+-\d+-\d+\s+\d+:\d+:\d+',self.log['Status'])
        
        self.log.timing = config.AttrDict()
        self.log.timing.end_time = None
        self.log.timing.start_time = None
        try:
            self.log.timing.end_time = dateutil.parser.parse(m[-1])
            self.log.timing.start_time = dateutil.parser.parse(m[0])
        except:
            pass

        self.end_time.append(self.log.timing.end_time)
        # Add the final completion time of the file to the end_time list,
        # to provide the end time for the last sequence.

    def update_electrodes(self, sequence=None):
        """Update electrode list X and Y coordinates (local survey coordinates)
        with information from ohm file and adr file.
        
        Parameters
        ----------
        sequence : None or int (default None)
            Indicates which sequence to use in update. If None is passed, all
            sequences will be used.
            
        Notes
        -----
        It probably does not make sense to allow updating electrodes only from
        some of the sequences. In that case, electrode locations would have to
        be recalculated from adr file, electrode spacing and profile origin 
        information. This is possible, but not implemented at the moment. 
        Presently, the method just takes the profile distances directly from the
        ohm file (sorted ascending) - and raises exception if all electrodes 
        read from eWP file are not in use in the configuration.
        """

        if sequence is None:
            sequence = range(len(self.data))
        
        if len(sequence) == 0:
            return
        
        # Make list of unique electrode positions from .ohm file sequence
        sn = 0
        elec = np.concatenate((self.data[sn]['C1'], self.data[sn]['C2'],
                               self.data[sn]['P1'], self.data[sn]['P2']))
        
        # if more sequences are to be processed, loop and add them to array.
        if len(sequence) > 1:
            for sn in sequence[1:]:
                new_elec = np.concatenate((self.data[sn]['C1'], 
                                           self.data[sn]['C2'],
                                           self.data[sn]['P1'], 
                                           self.data[sn]['P2']))
                elec = np.concatenate((elec, new_elec))
        elec = np.unique(elec)

        if self.electrodes is not None:
            # If electrode information is available from elsewhere,
            # update only profile X coordinates from OHM file
            if self.electrodes.shape[0] != elec.shape[0]:
                # We have the wrong number of electrodes, calculate from
                # adr file!
                if self.adr_file[0] is not None:
                    # If we have address file information,
                    # calculate the electrode X locations in profile coordinates
                    elec = (np.arange(self.adr_file[0].nTakeouts))*self.e_spacing
                    # use center of profile as X=0
                    elec = elec-np.max(elec)/2
                else:
                    return # return without adding profile coordinates,
                           # since we don't have the info available!
                    # raise ValueError('read_ohm_file: Number of electrodes do not match!')
            
            # Assume straight profile measurements, Y's are zeros
            self.electrodes['X'] = elec
            self.electrodes['Y'] = np.zeros_like(elec)
        else:
            # If no electrode information is available from eWP or other
            # set electrode X locations from ohm file data, leaving
            # Y and Z filled with zeros, and UTMX and UTMY masked.
            self.electrodes = np.ma.masked_all(elec.shape[0],
                                               self.elec_dtype)

            self.electrodes['enum'] = np.arange(elec.shape[0])+1
            self.electrodes['X'] = elec
            self.electrodes['Y'] = np.zeros_like(elec)
            self.electrodes['Z'] = np.zeros_like(elec)

    def split(self, n_data, protocol_names, protocol_types=None, ORG_filenames=['','']):
        """Split the existing dataset into two sequences, putting n_data in
        the first sequence and len(data[0])-n_data (the rest) in the second.
        
        Parameters
        ----------
        n_data : int
            The number of data points in the first data set. The rest will be 
            put in the second data set.
        
        protocol_names : list of strings
            List of two strings holding the name of the protocols used for 
            datacollection. Normally this is the name defined in the org file,
            but here it could be some other descriptive names.
        
        protocol_types : list of int (optional)
            List of two integers holding the protocol types (e.g. 11 for general
            surface array). If None, the existing protocol type is used.
        
        ORG_filenames : list of strings (optional)
            List of two strings holding the filename of the ORG files. Can be 
            empty strings (default)
        """
        
        if len(self.data) > 1:
            raise NotImplementedError('Splitting dataset which has already '
                                      'multiple sequnces is not implemented.')  
        
        # split the data
        data = self.data[0]
        self.data = []
        self.data.append(data[0:n_data])
        self.data.append(data[n_data:])
        
        # set number of data points
        self.ndata = [len(d) for d in self.data]
        
        self.n_protocols = 2
        
        # Set the protocol names
        if isinstance(protocol_names, (str, unicode)):
            raise ValueError("'protocol_names' must be a list of strings.")
        self.protocol_name = [p for p in protocol_names]
        
        # Set the protocol types
        if protocol_types is None:
            self.protocol_type.append(self.protocol_type[0])
        else:
            self.protocol_type = [p for p in protocol_types]
            
        # Set the ORG_filename
        self.ORG_filename = [p for p in ORG_filenames]
        
        # Interpolate start and end times
        if data.shape[0] > 0:
            delta_t = (self.end_time[0]-self.start_time[0])/data.shape[0]
        else:
            delta_t = dt.timedelta(seconds=10) # assume 10 secs
                                               # it does not matter since
                                               # there are no data!
            
        new_time = self.start_time[0] + delta_t*n_data
        new_time = new_time.replace(microsecond=0)
        self.start_time.append(new_time) 
        self.end_time.insert(0, new_time)
        
        # expand file_version list
        self.file_version.append(self.file_version[0])
        
        # expand address file list
        self.adr_file.append(self.adr_file[0])
        
        self.org_file = [None, None]
        

def read_ohm_data(filename, zip_file=None, **kwargs):
    """Read and return one OHM dataset from filesystem file or from inside 
    zip file. Return a class OHM_file instance.
    """
    if zip_file is None:
        return OHM_file(filename, **kwargs)
    else:
        if isinstance(zip_file, (str, unicode)):
            # open the zip file
            zip_file = zipfile.ZipFile(zip_file)
        elif not isinstance(zip_file, zipfile.ZipFile):
            raise ValueError('The zip_file argument must be a filename or '
                             'an open zipfile.ZipFile instance.')

        # Get the file name parts
        fpath, fname = os.path.split(filename)
        bname,fext = os.path.splitext(fname)
    
        # construct log file name
        log_name = os.path.join(bname+'.LOG')
        
        # Open the files

        ohm_file = zip_file.open(fname)
        log_file = zip_file.open(log_name)
        
        try:
            # instantiate OHM_file class
            return OHM_file(ohm_file, 
                            log_file=log_file,
                            **kwargs)
        finally:
            ohm_file.close()
            log_file.close()
            zip_file.close()

def read_all_in_zip(zip_file, **kwargs):
    """Read and return all OHM dataset from inside zip file. 
    Returns a list of class OHM_file instances.
    """

    if isinstance(zip_file, (str, unicode)):
        # open the zip file
        zip_file = zipfile.ZipFile(zip_file)
    elif not isinstance(zip_file, zipfile.ZipFile):
        raise ValueError('The zip_file argument must be a filename or '
                         'an open zipfile.ZipFile instance.')

    ohm_list = []
    
    # get the list of archive members and iterate over them
    nl = zip_file.namelist()
    for filename in nl:
        if not filename.endswith('.OHM'):
            continue # next if this is not an OHM file
        
        # This is an OHM file
        # Get the file name parts
        fpath, fname = os.path.split(filename)
        bname,fext = os.path.splitext(fname)
    
        # construct log file name
        log_name = os.path.join(bname+'.LOG')
        
        # Open the files

        ohm_file = zip_file.open(fname)
        log_file = zip_file.open(log_name)

        try:
            # instantiate OHM_file class
            ohm_list.append(OHM_file(ohm_file, 
                                    log_file=log_file,
                                    **kwargs))
        finally:
            ohm_file.close()
            log_file.close()
    
    zip_file.close()    
    
    return ohm_list
    
    
                            
class ESadr(object):
    def __init__(self, fname):
        self.readADR(fname)

    def eid2adr(self, eid):
        return self.adr[self.eid.index(eid)]

    def adr2eid(self, adr):
        return self.eid[self.adr.index(adr)]

    def eid2tko(self, eid):
        return self.takeout[self.eid.index(eid)]

    def adr2tko(self, adr):
        return self.takeout[self.adr.index(adr)]

    def readADR(self, fname):
        with open(fname,'r') as f:
            s = f.readline()
            s = s.split()
            self.nCables = int(s[0])
            self.takeoutsPerCable = int(s[1])
            s = f.readline()
            s = s.split()
            self.esepMultiplication = float(s[0])
            self.esepMultiplication = float(s[0])
            s = f.readline()
            s = s.split()
            self.nTakeouts = float(s[0])
            self.eid = []
            self.adr = []
            self.takeout = []
            for n in np.arange(self.nTakeouts):
                line = f.readline()
                s = re.split('[\s]',line.strip())
                self.eid.append(int(s[0]))
                self.adr.append(int(s[1]))
                self.takeout.append(s[2])


class ESorg(object):
    def __init__(self, fname):
        self.readORG(fname)

    def readORG(self, fname):
        with open(fname,'r') as f:
            # Read protocol type
            s = f.readline()
            self.type = int(s)

            # Read address file name
            s = f.readline()
            self.adr_file = s.strip()+'.adr'

            configs = []
            for line in f:
                s = re.split('[\s]',line.strip())
                configs.append(tuple(s))

        names = ['C1', 'C2', 'P1', 'P2']
        formats = ['i4', 'i4', 'i4', 'i4']
        dtype = dict(names = names, formats=formats)

        self.configs = np.array(configs, dtype=dtype)

