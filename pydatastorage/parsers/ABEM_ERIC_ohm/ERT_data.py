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

import config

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
        self.name = ""

        names =   ['enum', 'UTMX', 'UTMY', 'X', 'Y', 'Z']
        formats = ['i8', 'f8', 'f8', 'f8', 'f8', 'f8']
        self.elec_dtype = zip(names,formats)
        #self.elec_dtype = dict(names = names, formats=formats)
        self.electrodes = None

        names =   ['C1','C2','P1','P2','R','err','I','V','Stacks']
        formats = ['f8','f8','f8','f8','f8','f8','f8','f8','i4']
        self.data_dtype = zip(names,formats)
        #self.data_dtype = dict(names = names, formats=formats)
        self.data = None

        # initialize instance variables
        self.SRID = SRID
        self.start_time = None
        self.end_time = None
        self.electrodes = np.array([], dtype=self.elec_dtype)
        self.data = np.array([], dtype=self.data_dtype)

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

        if self.electrodes is not None:
            nelec = self.electrodes.shape[0]
        else:
            nelec = 0

        if self.data is not None:
            ndat = self.data.shape[0]
        else:
            ndat = 0

        if self.name:
            return '<ERT data set, {0} electrodes, {1} data points, Name: {2}>'.format(
                nelec, ndat, self.name)
        else:
            return '<ERT data set, {0} electrodes, {1} data points>'.format(
                nelec, ndat)

    def xyz2eid(self, x, y=0., z=0.):
        ix = ((self.electrodes['X']==x) &
             (self.electrodes['Y']==y) &
             (self.electrodes['Z']==z))

        return self.electrodes['enum'][ix]

    def iter_electrodes(self):
        for e in self.electrodes:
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
        
        self.org_file = None
        self.adr_file = None
        
        # read the OHM file data
        self.read_ohm_file(file)
        
        # read the accompanying log file
        if log_file is None:
            log_file = os.path.join(fpath,bname+'.log')
        
        self.read_ohm_log_file(log_file)

        # The OHM file may contain data from several configurations...
        if len(self.ORG_filename) > 1:
            raise NotImplementedError('Handling of multiple protocols in '
                                      'OHM-file is not implemented!')

        try:
            # read the org file, if possible.
            self.org_file = ESorg(os.path.join(self.config_path,
                                               self.ORG_filename[0]))
        except:
            pass
        
        try:
            # read the adr file, if possible.
            self.adr_file = ESadr(os.path.join(self.config_path,
                                               self.org_file.adr_file))
        except:
            pass

        # WHAT DOES THIS CALL DO ???????????
        self.update_electrodes()

        self.name = '+'.join(self.protocol_name)

    def read_ohm_file(self, file):
        """Parse ERIC OHM file, which contains resistivity/IP measurements
        collected with ABEM terrameters in remote setup.

        """
        
        if isinstance(file, (str, unicode)):
            f = open(file, 'r')
        else:
            f = file
            
        try:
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
            self.n_protocols = float(l)

            #if self.n_protocols != 1:
            #    raise ValueError('Handling of multiple protocol files not '
            #                     'yet implemented!')

            self.protocol_name = []
            self.protocol_type = []
            self.ORG_filename = []

            for ix in np.arange(self.n_protocols):
                # Parse protocol name and type:
                l, c = split_comments(f.readline(), '{')
                s = l.split()
                self.protocol_name.append(s[0])
                self.protocol_type.append(int(s[1]))

                # Parse ORG-filename:
                l, c = split_comments(f.readline(), '{')
                self.ORG_filename.append(l.strip())

            # -------------------------------------------------
            # Unsure wether this should be in the loop or not!!
            # -------------------------------------------------

            # Parse numeber of data and UNKNOWN integer!
            l, c = split_comments(f.readline(), '{')
            s = l.split()
            self.n_data = int(s[0])
            self.unknown1 = int(s[1])

            # Parse UNKNOWN integer!
            l, c = split_comments(f.readline(), '{')
            self.unknown2 = int(l.strip())

            # Parse start time and version number:
            l, c = split_comments(f.readline(), '{')
            s = l.split()
            time_string = ' '.join(s[0:2])
            self.start_time = dateutil.parser.parse(time_string)
            self.file_version = ' '.join(s[2:])


            # Set up the dtype for the structured array
            names =   ['C1','C2','P1','P2','R','err','?err_limit?','Stacks','I','V']
            formats = ['f8','f8','f8','f8','f8','f8','f8','i4','f8','f8']
            dtype = zip(names,formats)
            #dtype = dict(names = names, formats=formats)

            data = []

            # loop over remaining lines in file
            ix = 1
            while ix <= self.n_data:
                line = f.readline()
                if not line: break
                s = line.strip().split()
                tup = tuple([float(s[0]),
                            float(s[1]),
                            float(s[2]),
                            float(s[3]),
                            float(s[4]),
                            float(s[5])/100,
                            float(s[8])/1000,
                            float(s[4])*float(s[8])/1000,
                            int(s[7])])
                data.append(tup)
        finally:
            f.close()
            
        # Now construct the structured array with all the electrode information.
        self.data = np.array(data, dtype=self.data_dtype)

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
            with open(xmlfile, 'r') as f:
                xml_list = f.readlines()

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
        
        self.log_dict = config.etree_to_dict(self.log_xml)
        
        # What does this do?
        #m = re.findall('\d+-\d+-\d+\s+\d+:\d+:\d+',self.log_xml.Status.pyval)
        m = re.findall('\d+-\d+-\d+\s+\d+:\d+:\d+',self.log_dict['Global']['Status'])
        
        try:
            self.end_time = dateutil.parser.parse(m[1])
            self.start_time = dateutil.parser.parse(m[0])
        except:
            pass


    def update_electrodes(self):
        # Make list of unique electrode positions
        elec = np.concatenate((self.data['C1'], self.data['C2'],
                               self.data['P1'], self.data['P2']))
        elec = np.unique(elec)

        if self.electrodes is not None:
            # If electrode information is available from elsewhere,
            # update only profile X coordinates from OHM file
            if self.electrodes.shape[0] != elec.shape[0]:
                if self.adr_file is not None:
                    elec = (np.arange(self.adr_file.nTakeouts))*self.e_spacing
                    elec = elec-np.max(elec)/2
                else:
                    raise ValueError('read_ohm_file: Number of electrodes do not match!')

            self.electrodes['X'] = elec
            self.electrodes['Y'] = np.zeros_like(elec)
        else:
            # If no electrode information is available
            self.electrodes = np.ma.masked_all(elec.shape[0],
                                               self.elec_dtype)

            self.electrodes['enum'] = np.arange(elec.shape[0])+1
            self.electrodes['X'] = elec
            self.electrodes['Y'] = np.zeros_like(elec)
            self.electrodes['Z'] = np.zeros_like(elec)



def read_ohm_data(filename, zip_file=None, **kwargs):
    """Read and return one OHM dataset from filesystem file or from inside 
    zip file. Return a class OHM_file instance.
    """
    if zip_file is None:
        return OHM_file(filename, **kwargs)
    else:
        if isinstance(zip_file, (str, unicode)):
            # Get the file name parts
            fpath, fname = os.path.split(filename)
            bname,fext = os.path.splitext(fname)
        
            # construct log file name
            log_name = os.path.join(bname+'.LOG')
            
            # Open the files
            zip_file = zipfile.ZipFile(zip_file)
            ohm_file = zip_file.open(fname)
            log_file = zip_file.open(log_name)
            
            # instantiate OHM_file class
            return OHM_file(ohm_file, 
                            log_file=log_file,
                            **kwargs)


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

