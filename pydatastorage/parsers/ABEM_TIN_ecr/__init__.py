"""Module for parsing ABEM ERIC ohm files."""

import os
import numpy as np
import pdb

from pydatastorage.parsers import BaseParser
import ERT_data
import parse_ECR_data


class InCompleteParseError(Exception):
    pass
    

class Parser(BaseParser):
    name = "ABEM_TIN_ecr"
    
    def parse(self, eZ_file=None, eWP_file=None, config_path=None, **kwargs):
        print "-"*80
        print "{0} parser invoked.".format(self.name)
        print "-"*80
        print "-- data path: {0}".format(self.data_path)
        print "-- file patterns to match:", self.file_pattern_list
        print "-- {0} files to process.".format(len(self.file_list))
        
        # Allow for limiting the number of files processed
        max_file_count = kwargs.pop('max_file_count', None)
        try:
            max_file_count = int(max_file_count)
        except (ValueError, TypeError):
            max_file_count = None
        
        if max_file_count == 0:
            return True
        
        # Read eZ and eWP files
        
        # consider including them in kwargs and using pop with default None.
        # Might look cleaner in code...
        if eZ_file is not None:
            self.eZ_file = os.path.join(self.data_path, eZ_file)
        else:
            self.eZ_file = eZ_file
        
        if eWP_file is not None:
            self.eWP_file = os.path.join(self.data_path, eWP_file)
        else:
            self.eWP_file = eWP_file
        
        if config_path is None:
            self.config_path = os.path.dirname(self.eWP_file or self.eZ_file)
        else:
            self.config_path = config_path
        
        ERTlayout = ERT_data.ERTdata(eZfile=eZ_file, eWPfile=eWP_file,
                                     config_path=self.config_path)
        
        #print " "
        #print eZ_file
        #print eWP_file
        #print ERTlayout
        #print " "
        
        # Check if there are any sensors in table
        nsensors = len(self.h5dataset.group.Sensor)
        
        if nsensors == 0:
        # if no:
            
            # SRIDs are handled by the particular dataset class, here 
            # H5ERTTimeLapseGroup.
            # Only reason to handle it here, is if the eWP file does not have 
            # same SRID as the DataSet... but eWP file does not contain the 
            # SRID information, so we cannot check automatically...
            
            # Should consider implementing automatic conversion of coordinates...
            
            # Add all Sensors to Sensors table
            added = 0
            for e in ERTlayout.iter_electrodes():
                self.h5dataset.Sensor.add(SensorID=e['enum'], 
                                          SensorType='Electrode',
                                          CoordX=e['UTMX'],
                                          CoordY=e['UTMY'],
                                          CoordZ=e['Z'], 
                                          flush=False)
                added += 1
            self.h5dataset.h5file.flush()
            print "-- Added {0} electrodes to SensorEntity table".format(added)
            
        elif nsensors > 0:
        # if yes:
            # Check that SRIDs match
            #if not self.h5dataset.group.SensorEntity._v_attrs['SRID'] == ERTlayout.SRID:
            #    raise ValueError('SRID of H5DataFile does not match new dataset. Aborting!')
            
            # See comment above about checking SRIDs...

            # Check that each electrode is present and correctly named
            for e in ERTlayout.iter_electrodes():
                r = self.h5dataset.group.Sensor.read_where('SensorID=={0}'.format(e['enum']))
                if not (r and 
                        r[0]['SensorType'] == 'Electrode' and 
                        np.allclose(r[0]['CoordX'], e['UTMX']) and
                        np.allclose(r[0]['CoordY'], e['UTMY']) and
                        np.allclose(r[0]['CoordZ'], e['Z'])):
                    raise ValueError('SensorsEntities do not match Electrodes. Aborting!') 
            
            print "-- All electrodes present in SensorEntity table." 

        print " "
        
        filecount = 0
        # Parse individual data files
        for fx, filename in enumerate(self.file_list):
            success = self.parse_file(filename, **kwargs)
            if success:
                filecount += 1

            if (max_file_count is not None and fx >= max_file_count):
                # Stop processing if max_file_count is specified
                # and reached.
                break
        
        print "Finished parsing... {0} of {1} files added.".format(filecount,
                                                            len(self.file_list))
        return True # If parsing of file was successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        #print "   Parsing file: {0}".format(filename)
        
        relative_file = filename.replace(self.data_path, '').decode('string-escape')
        # The .decode call is to solve a problem occuring when relative_file
        # starts with a \ and a character that forms an escape sequence.
        # This character sequence is apparently handled differently in the 
        # write-string-to-table method and the getWhereList method of pytables.
        
        # Check if file is already in the data store
        if self.h5dataset.DataFile.exists('FileName', relative_file):
            if self.h5dataset.DataFile.is_import_complete(FileName=relative_file):
                # File is already parsed, we can just return.
                return False
            else:
                raise InCompleteParseError('Previous attempt at importing this '
                            'file terminated prematurely. '
                            'Aborting file {0}'.format(relative_file))
        
        
        # Parse individual data points and add them to Sensor Properties table
        try:
            ECRdata = parse_ECR_data.ECR_file(filename)
        except parse_ECR_data.ParseError as e:
            print "   Parsing file: {0}".format(relative_file)
            print "   Parser error: {0}".format(e)
            return False
        
        file_id = self.h5dataset.DataFile.add(FileName=relative_file)
        
        
        # -----------------------------------------------------------------        
        # Add a ParameterSet
        
        # add the configuration info to the parameter set
        ps = []
        ps.append({'Name': 'Sequence', 
                   'Value': 'ElectrodeTest'})
       
        # check if this combination of parameters is already in the tables
        psid = self.h5dataset.ParameterSet.find(ps) # checks the last 5 sets
        
        # psid is now the ID of the last parameterset that equals this one,
        # or None, if none were found that matches. 
        
        if psid is None:
            # add parameterset if it does not exist
            for p in ps:
                psid = self.h5dataset.ParameterSet.add(ParameterSetID=psid, **p)
        
        # -----------------------------------------------------------------        
        # Add a time slice
        
        timestamp = self.h5dataset.get_timestamp(ECRdata.start_time)
        kwgs = dict()
        kwgs['SliceID'] = None # Use next available ID
        kwgs['TimeStamp'] = timestamp
        kwgs['ParameterSetID'] = psid
        SliceID = self.h5dataset.TimeSlice.add(**kwgs)
        
        for d in ECRdata:
            # Handle Resistance
            timestamp = self.h5dataset.get_timestamp(d['time'])
            kwgs = dict()
            kwgs['SensorID'] = d['eid'] # the 'eid' from ECR files originates
                                        # from the electrode number in the
                                        # address file. This is also used as
                                        # SensorID by ABEM_ERIC_ohm parser,
                                        # so it should be safe to do this!
            kwgs['TimeStamp'] = timestamp
            kwgs['Name'] = 'ECR FocusOne'
            kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='R')
            kwgs['Value'] = d['V']/d['I']
            kwgs['Stdev'] = d['V']*d['err']/100/d['I']
            kwgs['Masked'] = False
            kwgs['SliceID'] = SliceID
            self.h5dataset.SensorProperty.add(append=True, flush=False, **kwgs)
            
            # Handle current
            kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='I')
            kwgs['Value'] = d['I']
            kwgs['Stdev'] = np.NaN
            kwgs['Masked'] = False
            self.h5dataset.SensorProperty.add(append=True, flush=False, **kwgs)
            
            # Handle stacks
            kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='Stacks')
            kwgs['Value'] = d['stacks']
            kwgs['Stdev'] = np.NaN
            kwgs['Masked'] = False
            self.h5dataset.SensorProperty.add(append=True, flush=False, **kwgs)
        
        self.h5dataset.DataFile.set_import_complete(file_id, True)
        self.h5dataset.h5file.flush()
        
        # Times must be interpolated from start and end times, assuming all
        # measurements took the same amount of time. 
        
        # There should be a failsafe mode to catch unfinished files, where
        # the end time has not been recorded. In these cases, use e.g. hard
        # coded measurement time of 10 sec, or allow for a default time to be
        # passed from the station.xml file
        
        return True