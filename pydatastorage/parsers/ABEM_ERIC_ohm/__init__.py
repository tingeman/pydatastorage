"""Module for parsing ABEM ERIC ohm files."""

import os.path
import numpy as np
import zipfile
import pdb
import re
import datetime as dt
import dateutil.parser
import dateutil.tz
import time

from pydatastorage.parsers import BaseParser

from . import ERT_data


class InCompleteParseError(Exception):
    pass

    
class Parser(BaseParser):
    name = "ABEM_ERIC_ohm"
    
    def parse(self, eZ_file=None, eWP_file=None, config_path=None, **kwargs):
        print("-"*80)
        print("{0} parser invoked.".format(self.name))
        print("-"*80)
        print("-- data path: {0}".format(self.data_path))
        print("-- file patterns to match:", self.file_pattern_list)
        print("-- {0} files to process.".format(len(self.file_list)))
        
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
            
        self.SRID = kwargs['eWP_SRID']
        
        ERTlayout = ERT_data.ERTdata(eZfile=self.eZ_file, 
                                     eWPfile=self.eWP_file,
                                     SRID=self.SRID,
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
            print("-- Added {0} electrodes to SensorEntity table".format(added))
            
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
            
            print("-- All electrodes present in SensorEntity table.") 

        print(" ")
        
        fx = 0
        filecount = 0
        # Parse individual data files (should be either zip or ohm files)
        for filename in self.file_list:
            # if filename is a zip file:
            #     Get the list of ohm files inside zip file
            #     iterate over the ohm files and pass them
            #           one by one to parse_file
            
            # or we could put it in the __init__ method to expand the
            # file_list to hold tuples of (filename, zip_file), where 
            # zip_file would be None, if it is a file system file...
            
            # No, probably better to keep file_list in same format for all
            # parsers, and handle the expansion here...
            
            file_list = []
            if filename.endswith('.zip'):
                kwargs['zip_file'] = filename
                # Iterate over .ohm files in the zip file, and
                # add them to file_list
                zfile = zipfile.ZipFile(filename)
                info = zfile.infolist()
                for i in info:
                    # pt we don't handle subdirs inside zip-file
                    if i.filename.lower().endswith('.ohm'):
                        # append any ohm file inside zip file to the file_list
                        file_list.append(i.filename)
            else:
                # if this is not a zip-file, just append the name to file_list
                file_list.append(filename)
            
            # print file_list
            
            # now parse each file in file_list...
            # ... this will contain a single ohm file, or
            # ... all the ohm-files inside a single zip file.
            for f in file_list:
                success = self.parse_file(f, **kwargs)
                if success:
                    filecount += 1
                fx += 1
                #print fx, max_file_count    
                if max_file_count is not None and fx >= max_file_count:
                    # Stop processing if max_file_count is specified
                    # and reached.
                    break
            
            if max_file_count is not None and fx >= max_file_count:
                # Stop processing if max_file_count is specified
                # and reached.
                break
                
        print("Finished parsing... {0} of {1} files added.".format(filecount,
                                                            len(self.file_list)))
        return True # If parsing of file was successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        print("   Parsing file: {0}".format(filename))
        
        # ---------------------------------------------------------------------
        # Get the timezone designator from the xml tag
        tz = kwargs.pop('timezone','+00:00') # assume UTC time if no tz given
        
        # parse the string to get a tzinfo instance...
        m = re.search('([zZ]{0,1})([-+]{0,1})([0-9]{2})[:]*([0-9]{2})', tz)
        z, sign, hrs, min = m.groups()
        # convert each group to the corresponsing number of seconds
        tz_secs = int(hrs)*3600+int(min)*60
        if sign == '-':
            # Take the sign into account
            tz_secs = tz_secs*-1
        
        # Create the timezone offset instance
        tzinfo = dateutil.tz.tzoffset(None, tz_secs)
        
        # ---------------------------------------------------------------------
        # Get the filename relative to data_path
        
        relative_file = filename.replace(self.data_path, '').replace('\\','/')
        # make sure to use forward slash as path separator, as pandas does not
        # properly handle comparisons involving strings with back slashes.
        
        # Check if file is already in the data store
        if self.h5dataset.DataFile.exists('FileName', relative_file):
            if self.h5dataset.DataFile.is_import_complete(FileName=relative_file):
                # File is already parsed, we can just return.
                return False
            else:
                raise InCompleteParseError('Previous attempt at importing this '
                            'file terminated prematurely. '
                            'Aborting file {0}'.format(relative_file))
        
        # All of the measurements are inside zip-files.
        # The zip files may or may not contain several ohm files, but
        # this is handled in the main parser method. Here we should just
        # worry about the filename passed. This file may be inside a zip file, 
        # in which case the zip_file argument is present.

        ohm_file = ERT_data.read_ohm_data(filename,
                                          zip_file=kwargs.pop('zip_file', None),
                                          eWPfile=self.eWP_file,
                                          eZfile=self.eZ_file,
                                          SRID=self.SRID,
                                          config_path=self.config_path)
        if ohm_file.status == 'incomplete':
            # The file did not parse correctly, write to screen and
            # return without success.
            print('Parsing of the data set was incomplete!')
            print('Aborting file {0}'.format(relative_file))
            return False
                                          
        # Correct for a few cases where both protocols were collected
        # as one.
        
        if ohm_file.protocol_name[0] == 'ScGr64_9':
            ohm_file.split(233, ['Sc64_9', 'Gr64_9'])
        
        # Add the data file to the file list in the dataset
        file_id = self.h5dataset.DataFile.add(FileName=relative_file)
        
        # ---------------------------------------------------------------------
        # Parse instrument parameters
        cfg = ohm_file.get_parameters()
        
        # Create the ParameterSet list
        base_ps = []
        
        cfg_info = {'TakeOutSpacing': 'Distance',
                    'Rdelay':         'Time',
                    'Rtime':          'Time',
                    'Btime':          'Time',
                    'MinI':           'I',
                    'MinItest':       'I',
                    'MaxI':           'I',
                    'VarCoefLimit':   'pct',
                    'MinCycles':      'Stacks',
                    'MaxCycles':      'Stacks'}
        
        # Iterate over items in cfg dict
        for k,v in list(cfg.items()):
            if k in list(cfg_info.keys()):
                # If this is one we have chosen to store, add it to list
                if isinstance(v, str):
                    base_ps.append(dict(Name=k, Value=v))
                else:
                    DataTypeID = self.h5dataset.get_datatypeid(Name=cfg_info[k])
                    base_ps.append(dict(Name=k, Value=v, 
                                        DataTypeID=DataTypeID))
        
        # ---------------------------------------------------------------------
        # iterate over all sequences
        for snum in range(ohm_file.n_protocols):
            
            # -----------------------------------------------------------------        
            # Add a ParameterSet
            
            # add the configuration info to the parameter set
            ps = list(base_ps)
            ps.append({'Name': 'Sequence', 
                       'Value': ohm_file.protocol_name[snum]})
           
            # check if this combination of parameters is already in the tables
            psid = self.h5dataset.ParameterSet.find(ps) # checks the last 5 sets
            
            # psid is now the ID of the last parameterset that equals this one,
            # or None, if none were found that matches. 
            
            if psid is None:
                # add parameterset if it does not exist
                for p in ps:
                    psid = self.h5dataset.ParameterSet.add(ParameterSetID=psid,
                                                           **p)
            # -----------------------------------------------------------------        
            # Add a time slice

            # Prepare and add TimeSlice for this dataset
            start_time = ohm_file.start_time[snum].replace(tzinfo=tzinfo)
            timestamp = self.h5dataset.get_timestamp(start_time)
            kwgs = dict()
            kwgs['SliceID'] = None # Use next available ID
            kwgs['TimeStamp'] = timestamp
            kwgs['ParameterSetID'] = psid
            kwgs['FileID'] = file_id
            sid = self.h5dataset.TimeSlice.add(**kwgs)
            
            print("   - adding {0} data points.".format(len(ohm_file.data[snum])), end=' ')
            print(" Timing info: ", end=' ')
            timing_start = time.perf_counter()
            # -----------------------------------------------------------------
            # Add the quadrupole data to table
            
            # Within one sequence, the Quadrupoles are assumed unique. So we do 
            # not have to flush after adding each quadrupole, because there 
            # will not be another measurement using the same quadrupole in the 
            # same sequence (and thus it makes not matter that we cannot search
            # rows that are not yet flushed.
            
            # Check if this is first addition to the Quadrupole table:
            if len(self.h5dataset.Quadrupole) == 0:
                # if table is empty, all quadrupoles are missing
                # and we never have to search for Quadrupoles!
                add_all_quadrupoles = True
            else:
                # Quadrupoles are available in table, so we have to search
                # for existing quadrupoles
                add_all_quadrupoles = False
            
            qid = None
            next_qid = self.h5dataset.Quadrupole.get_next_id('QuadrupoleID')
            
            for ix, dat in enumerate(ohm_file.iter_data(sequence=snum)):
                
                kwgs = {'A_ID': ohm_file.xyz2eid(dat['C1']),
                        'B_ID': ohm_file.xyz2eid(dat['C2']),
                        'M_ID': ohm_file.xyz2eid(dat['P1']),
                        'N_ID': ohm_file.xyz2eid(dat['P2'])}
                
                qid = None
                
                if not add_all_quadrupoles:
                    # Workaround to avoid flushing table after each add
                    # Check if the quadrupole is in the table
                    qkey = self.h5dataset.Quadrupole._get_quadrupolekey(**kwgs)
                    qid = self.h5dataset.Quadrupole.get_quadrupoleid(
                                                            QuadrupoleKey=qkey)
                
                if qid is None:
                    # Quadrupole was not there
                    # so assing next id and increase counter
                    qid = next_qid
                    next_qid += 1
                    
                qdata = dict(QuadrupoleID=qid, **kwgs)
                
                qid = self.h5dataset.Quadrupole.add(flush=False, **qdata)

            # Now flush the table!
            self.h5dataset.Quadrupole.node.flush()
            print("Quadrupoles: {0:.2f} s, ".format((time.perf_counter() - timing_start)), end=' ')
            timing_start = time.perf_counter()
            
            # -----------------------------------------------------------------
            # Prepare time interpolation
            
            # Times must be interpolated from start and end times, assuming 
            # all measurements took the same amount of time. 
    
            # There should be a failsafe mode to catch unfinished files, where
            # the end time has not been recorded. In these cases, use e.g. hard
            # coded measurement time of 10 sec, or allow for a default time to be
            # passed from the station.xml file
            
            # From one OHM file from ILULISSAT:
            # (4*60*60+35*60+45)/1625 ~ 10 sec per meassurement
            
            # Start_time was calculated above!
            # start_time = ohm_file.start_time[snum].replace(tzinfo=tzinfo)
            end_time = ohm_file.end_time[snum].replace(tzinfo=tzinfo)
            
            if end_time is None or len(ohm_file.data[snum])==0:
                # End time has not been recorded. We will assume 10 sec
                # per measurement and estimate measurement times on this
                # basis.
                delta_t = dt.timedelta(seconds=10)
            else:
                # Calculate the average time per measurement
                delta_t = (end_time - start_time)/len(ohm_file.data[snum])

            # -----------------------------------------------------------------
            # Parse individual data points and add them to measurements table
                
            mid = self.h5dataset.Measurement.get_next_id('MeasureID')
            for ix, dat in enumerate(ohm_file.iter_data(sequence=snum)):
            
                # -------------------------------------------------------------
                # Add actual data

                # create the QuadrupoleKey
                kwgs = {'A_ID': ohm_file.xyz2eid(dat['C1']),
                        'B_ID': ohm_file.xyz2eid(dat['C2']),
                        'M_ID': ohm_file.xyz2eid(dat['P1']),
                        'N_ID': ohm_file.xyz2eid(dat['P2'])}
                qkey = self.h5dataset.Quadrupole._get_quadrupolekey(**kwgs)
                
                # Handle Resistance
                
                timestamp = self.h5dataset.get_timestamp(start_time+ix*delta_t)
                kwgs = dict()
                kwgs['MeasureID'] = mid
                kwgs['TimeStamp'] = timestamp 
                kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='R')
                kwgs['Value'] = dat['R']
                kwgs['Stdev'] = dat['R']*dat['err'] # Not sure about this!
                kwgs['SeqNum'] = 0
                kwgs['Masked'] = False
                kwgs['QuadrupoleKey'] = qkey
                kwgs['SliceID'] = sid
                mid = self.h5dataset.Measurement.add(append=True, 
                                                     flush=False, **kwgs)
                
                # Handle current
                kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='I')
                kwgs['Value'] = dat['I']
                kwgs['Stdev'] = np.NaN
                kwgs['Masked'] = False
                self.h5dataset.Measurement.add(append=True, flush=False, **kwgs)

                # Handle stacks
                kwgs['DataTypeID'] = self.h5dataset.get_datatypeid(Name='Stacks')
                kwgs['Value'] = dat['Stacks']
                kwgs['Stdev'] = np.NaN
                kwgs['Masked'] = False
                self.h5dataset.Measurement.add(append=True, flush=False, **kwgs)
                
                # Increase the MeasureID by one
                mid += 1
                
            # Flush Measurement table
            self.h5dataset.Measurement.node.flush()
            
            print("Measurements: {0:.2f} s".format((time.perf_counter() - timing_start)))
        self.h5dataset.DataFile.set_import_complete(file_id, True)
        self.h5dataset.h5file.flush()
        
        return True