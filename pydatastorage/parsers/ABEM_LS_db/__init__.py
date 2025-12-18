"""Module for parsing ABEM Terrameter LS db files."""
import sys
import os
import numpy as np
import warnings
import time
try:
    import ipdb as pdb
except: 
    import pdb
import ast

from pydatastorage.parsers import BaseParser
from . import ERT_data
from . import pyabemls


import cProfile, pstats, io
import functools

def profileit(func):
    def inner(func):
        @functools.wraps(func)  
        def wrapper(*args, **kwargs):
            datafn = func.__name__ + ".profile" # Name the data file sensibly
            prof = cProfile.Profile()
            retval = prof.runcall(func, *args, **kwargs)
            s = io.StringIO()
            sortby = 'cumulative'
            ps = pstats.Stats(prof, stream=s).sort_stats(sortby)
            ps.print_stats()
            with open(datafn, 'w') as perf_file:
                perf_file.write(s.getvalue())
            return retval
        return wrapper
    return inner




tz_string = '+00:00'

class InCompleteParseError(Exception):
    pass
    

class Parser(BaseParser):
    name = "ABEM_LS_db"
    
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
                        r[0]['SensorType'].decode() == 'Electrode' and 
                        np.allclose(r[0]['CoordX'], e['UTMX']) and
                        np.allclose(r[0]['CoordY'], e['UTMY']) and
                        np.allclose(r[0]['CoordZ'], e['Z'])):
                    raise ValueError('SensorsEntities do not match Electrodes. Aborting!') 
            
            print("-- All electrodes present in SensorEntity table.") 

        print(" ")
        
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
        
        print("Finished parsing... {0} of {1} files added.".format(filecount,
                                                            len(self.file_list)))
        return True # If parsing of file was successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        print("   Parsing file: {0}".format(filename))
        
        relative_file = filename.replace(self.data_path, '').replace('\\','/')
        # make sure to use forward slash as path separator, as pandas does not
        # properly handle comparisons involving strings with back slashes.
        
        # Check if file is already in the data store
        if self.h5dataset.DataFile.exists('FileName', relative_file):
            if self.h5dataset.DataFile.is_import_complete(FileName=relative_file):
                # File is already parsed, we can just return.
                return False
            else:
                #fileinfo = self.h5dataset.DataFile.node.read_where('FileName == "{0}"'.format(relative_file))
                #file_id = fileinfo['FileID'][0]
                #pdb.set_trace()
                self.h5dataset.remove_file(relative_file)
                print('Incomplete file removed from dataset ({0})'.format(relative_file))
                #raise InCompleteParseError('Previous attempt at importing this '
                #            'file terminated prematurely. '
                #            'Aborting file {0}'.format(relative_file))
        
        xml_path = kwargs.pop('xml_path', self.data_path)

        # Parse individual data points and add them to Sensor Properties table
        try:
            ls_proj = pyabemls.ABEMLS_project(filename, xml_path=xml_path)
        except:
            print("   Parsing file: {0}".format(relative_file))
            print("   Parser error: {0}".format(sys.exc_info()))
            return False
        
        file_id = self.h5dataset.DataFile.add(FileName=relative_file)
        

        # -----------------------------------------------------------------
        # From old script!
        
        dc_only = kwargs.pop('dc_only', False)
        if isinstance(dc_only, str):
            dc_only = ast.literal_eval(dc_only)
        
        # iterate through tasks in project
        for ix in np.arange(len(ls_proj.tasks)):
            task_id = ls_proj.tasks.ID[ix]

            if ls_proj.tasks.nECRdata[ix] > 0 or ls_proj.has_measurements(task_id=task_id):
                # If data is available, add the task info to datastorage.
                slice_id = add_task(h5dataset=self.h5dataset, 
                                    abem_ls_project=ls_proj, 
                                    task_id=task_id,
                                    file_id=file_id,
                                    dc_only=dc_only)
            else:
                # If neither ECR nor measurements are available, skip the task.
                continue

        self.h5dataset.DataFile.set_import_complete(file_id, True)
        self.h5dataset.h5file.flush()
        
        # Times must be interpolated from start and end times, assuming all
        # measurements took the same amount of time. 
        
        # There should be a failsafe mode to catch unfinished files, where
        # the end time has not been recorded. In these cases, use e.g. hard
        # coded measurement time of 10 sec, or allow for a default time to be
        # passed from the station.xml file
        
        return True


def add_task(h5dataset=None, abem_ls_project=None, task_id=None, file_id=None,
             dc_only=False):
    """Adds a slice to dataset based on the specified ABEM LS task. Will add relevant information to relevant ParamSet.
    If ECR data is available, ECR relevant parameters will be added.
    If measurements are available, settings relevant to the measurements will be added.

    :param h5dataset: datastorage.h5io.ert_timelapse.ERTTimeLapseDataSet instance
        The datastorage instance where information is to be added.
    :param abem_ls_project: pyabemls.ABEMLS_project instance
        The open ABEM Terrameter LS project, from where to get the data
    :param task_id:
        The TaskID of the task to add.
    :param file_id:
        The FileID of the file from which the task originates.
    :param dc_only:
        Switch to toggle importing only dc resistivity data
        
    :return: integer
        Returns the id of the slice just added.
    """
    
    task_info = abem_ls_project.tasks.loc[abem_ls_project.tasks['ID'] == task_id]

    has_ecr = bool(task_info['nECRdata'].values[0])
    has_measurements = abem_ls_project.has_measurements(task_id=task_id)

    if not (has_ecr or has_measurements):
        return

    task, etest = abem_ls_project.get_task(task_id=task_id)
    task_settings = abem_ls_project.get_settings_dict(task_id=task_id)
    task_sessions = abem_ls_project.get_sessions(task_id=task_id)
    
    # Figure out which Acquisition settings to add
    session_id = choose_acq_session(task, etest, task_settings, task_sessions)

    # -----------------------------------------------------------------
    # Add a ParameterSet

    # add the configuration info to the parameter set
    ps = []
    ps.append({'Name': 'TaskName',
               'Value': task_info['Name'].values[0]})
    ps.append({'Name': 'Sequence',
               'Value': os.path.basename(task_info['ProtocolFile'].values[0])})
    ps.append({'Name': 'SpreadFile',
               'Value': os.path.basename(task_info['SpreadFile'].values[0])})

    # Add all the settings to the paramter dictionary
    for k,v in list(task_settings[session_id].items()):
        ps.append({'Name': k, 'Value': v})

    # check if this combination of parameters is already in the tables
    psid = h5dataset.ParameterSet.find(ps, index_list=list(range(-1,-21,-1))) # checks the last 20 sets

    # -----------------------------------------------------------------
    # Now we start adding...

    # -----------------------------------------------------------------
    # Add a parameter set

    # psid is now the ID of the last parameterset that equals this one,
    # or None, if none were found that matches.
    if psid is None:
        # add parameterset if it does not exist
        for p in ps:
            psid = h5dataset.ParameterSet.add(ParameterSetID=psid, **p)

    # -----------------------------------------------------------------
    # Add a time slice

    timestamp = h5dataset.get_timestamp(task_info['Time'].values[0]+tz_string)
    kwgs = dict()
    kwgs['SliceID'] = None # Use next available ID
    kwgs['TimeStamp'] = timestamp
    kwgs['ParameterSetID'] = psid
    kwgs['FileID'] = file_id
    SliceID = h5dataset.TimeSlice.add(**kwgs)

    if has_ecr:
        if task_settings[session_id]['ElectrodeTest'] == 1:
            ecr_type = "ECR FocusOne"
        else:
            ecr_type = "ECR ElectrodePairs"
        add_ecr_data(h5dataset, etest, slice_id=SliceID, task_id=task_id,
                     abem_ls_project=abem_ls_project, ecr_type=ecr_type)

    if has_measurements:
        print("   - adding {0} data points.".format(np.sum(task.DatatypeID==2)), end=' ')
        print(" Timing info: ", end=' ')        
        add_quadrupole_data(h5dataset, task_id=task_id, abem_ls_project=abem_ls_project)
        add_measurement_data(h5dataset, task, task_id=task_id, slice_id=SliceID, 
                             abem_ls_project=abem_ls_project,
                             dc_only=dc_only)



def add_ecr_data(h5dataset=None, ecr_data=None, slice_id=None, task_id=None,
                 abem_ls_project=None, ecr_type='ECR'):
    """Adds ECR data to the datastorage for the specified slice.


    :param h5dataset: datastorage.h5io.ert_timelapse.ERTTimeLapseDataSet instance
        The datastorage instance where information is to be added.
    :param slice_id: integer
        The SliceID of the current slice which data should be added to.
    :param abem_ls_project: pyabemls.ABEMLS_project instance
        The open ABEM Terrameter LS project, from where to get the data
    :param task_id:
        The TaskID of the task to add.
    :return:
    """
    
    # New code appending all rows at once
    if True:
        rowlist = []
        for _,row in ecr_data.iterrows():      # _ is an index which is not used
            eid = abem_ls_project.get_electrode_id(switch_address=row['SwitchAddress'],
                                                   switch_number=row['SwitchNumber'],
                                                   task_id=task_id)

            # Handle Resistance
            timestamp = h5dataset.get_timestamp(row['Time']+tz_string)
            kwgs = dict()
            kwgs['SensorID'] = eid
            kwgs['TimeStamp'] = timestamp
            kwgs['Name'] = 'ECR FocusOne'
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='R')
            kwgs['Value'] = row['ResistanceValue']
            kwgs['Stdev'] = np.nan
            kwgs['Masked'] = False
            kwgs['SliceID'] = slice_id
            rowlist.append(tuple(kwgs.values()))
            
            # Handle current
            kwgs = dict()
            kwgs['SensorID'] = eid
            kwgs['TimeStamp'] = timestamp
            kwgs['Name'] = 'ECR FocusOne'
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='I')
            kwgs['Value'] = row['CurrentValue']
            kwgs['Stdev'] = np.nan
            kwgs['Masked'] = False
            kwgs['SliceID'] = slice_id
            rowlist.append(tuple(kwgs.values()))
            
        h5dataset.SensorProperty.append_rows(rowlist, flush=True)
        
    else:   # old code adding rows one by one
        for _,row in ecr_data.iterrows():      # _ is an index which is not used
            eid = abem_ls_project.get_electrode_id(switch_address=row['SwitchAddress'],
                                                   switch_number=row['SwitchNumber'],
                                                   task_id=task_id)

            # Handle Resistance
            timestamp = h5dataset.get_timestamp(row['Time']+tz_string)
            kwgs = dict()
            kwgs['SensorID'] = eid
            kwgs['TimeStamp'] = timestamp
            kwgs['Name'] = 'ECR FocusOne'
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='R')
            kwgs['Value'] = row['ResistanceValue']
            kwgs['Stdev'] = np.nan
            kwgs['Masked'] = False
            kwgs['SliceID'] = slice_id
            h5dataset.SensorProperty.add(append=True, flush=False, **kwgs)

            # Handle current
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='I')
            kwgs['Value'] = row['CurrentValue']
            kwgs['Stdev'] = np.nan
            kwgs['Masked'] = False
            kwgs['SliceID'] = slice_id
            h5dataset.SensorProperty.add(append=True, flush=False, **kwgs)

        h5dataset.h5file.flush()

def add_quadrupole_data(h5dataset=None, task_id=None, abem_ls_project=None):
    """Adds quadrupole information to the datastorage for the specified slice.

    :param h5dataset: datastorage.h5io.ert_timelapse.ERTTimeLapseDataSet instance
        The datastorage instance where information is to be added.
    :param abem_ls_project: pyabemls.ABEMLS_project instance
        The open ABEM Terrameter LS project, from where to get the data
    :param task_id:
        The TaskID of the task to add.
    """

    # -----------------------------------------------------------------
    # Add the quadrupole data to table

    # Within one sequence, the Quadrupoles are assumed unique. So we do
    # not have to flush after adding each quadrupole, because there
    # will not be another measurement using the same quadrupole in the
    # same sequence (and thus it makes no matter that we cannot search
    # rows that are not yet flushed.

    timing_start = time.perf_counter()

    # Check if this is first addition to the Quadrupole table:
    if len(h5dataset.Quadrupole) == 0:
        # if table is empty, all quadrupoles are missing
        # and we never have to search for Quadrupoles!
        add_all_quadrupoles = True
    else:
        # Quadrupoles are available in table, so we have to search
        # for existing quadrupoles
        add_all_quadrupoles = False

    # Prepare for loop
    next_qid = h5dataset.Quadrupole.get_next_id('QuadrupoleID')
    dp_abmn = abem_ls_project.get_quadrupoles(task_id=task_id)
    
    rowlist = []
    
    for _,e in dp_abmn.iterrows():     # _ is an index which is not used
        c1 = abem_ls_project.get_electrode_id(e.APosX, e.APosY, e.APosZ, task_id=task_id)
        c2 = abem_ls_project.get_electrode_id(e.BPosX, e.BPosY, e.BPosZ, task_id=task_id)
        p1 = abem_ls_project.get_electrode_id(e.MPosX, e.MPosY, e.MPosZ, task_id=task_id)
        p2 = abem_ls_project.get_electrode_id(e.NPosX, e.NPosY, e.NPosZ, task_id=task_id)

        kwgs = {'A_ID': c1, 'B_ID': c2, 'M_ID': p1, 'N_ID': p2}
        qid = None
        qkey = h5dataset.Quadrupole._get_quadrupolekey(**kwgs)

        if not add_all_quadrupoles:
            # Workaround to avoid flushing table after each add
            # Check if the quadrupole is in the table
            #qkey = h5dataset.Quadrupole._get_quadrupolekey(**kwgs)
            qid = h5dataset.Quadrupole.get_quadrupoleid(QuadrupoleKey=qkey)

        if qid is None:
            # Quadrupole was not there
            # so assign next id and increase counter
            qid = next_qid
            next_qid += 1
            qdata = dict(QuadrupoleID=qid, QuadrupoleKey=qkey, **kwgs)
            rowlist.append(tuple(qdata.values()))            
            
        #qdata = dict(QuadrupoleID=qid, **kwgs)
        #qid = h5dataset.Quadrupole.add(flush=False, **qdata)
    
    if len(rowlist) > 0:
        qid = h5dataset.Quadrupole.append_rows(rowlist, flush=True)

    # Now flush the table!
    #h5dataset.Quadrupole.node.flush()
    print("Quadrupoles: {0:.2f} s, ".format((time.perf_counter() - timing_start)), end=' ')
    timing_start = time.perf_counter()


#@profileit("profile_add_measurement_data")
def add_measurement_data(h5dataset=None, task_data=None, task_id=None,
                         slice_id=None, abem_ls_project=None,
                         dc_only=False):
    """Adds measurement data to the datastorage for the specified slice.

    :param h5dataset: datastorage.h5io.ert_timelapse.ERTTimeLapseDataSet instance
        The datastorage instance where information is to be added.
    :param slice_id: integer
        The SliceID of the current slice which data should be added to.
    :param abem_ls_project: pyabemls.ABEMLS_project instance
        The open ABEM Terrameter LS project, from where to get the data
    :param task_id:
        The TaskID of the task to add.
    :return:
    """

    timing_start = time.perf_counter()

    # -----------------------------------------------------------------
    # Parse individual data points and add them to measurements table

    ds_mid = h5dataset.Measurement.get_next_id('MeasureID')
    MN_channels = list(range(1,13))

    # Iterate over all unique measurements
    for mid in task_data.MeasureID.unique():
        tempid = np.array(task_data['MeasureID']==mid)
        tempid = np.nonzero(tempid)[0]
        mdata = task_data.iloc[tempid]
        #mdata = task_data[np.array(task_data.MeasureID==mid)]

        # Terramerter LS channel layout:
        #
        # Ch 00:    ?? Current and resistance is reported for this channel
        #                 But the current reported does not match the one
        #                 that can be calculated based on R and U values
        #                 reported for channels 01 to 04 on DTU instrument.
        # Ch 01-12: MN (potential electrodes) measurement channels
        # Ch 13:    ?? ResDeltaV is reported for this channel. But what does
        #                 it signify? Is it the Voltage drop across the
        #                 current electrodes?
        # Ch 14:    Monitors the current transmitted across AB electrodes.
        #                 The value reported for I for channel 14 corresponds
        #                 to the current that can be calculated from R and U
        #                 values reported for channels 01 to 04 on DTU unit.
        
        if np.any(mdata.Channel == 14):
            tx_current_id = np.logical_and(mdata.Channel==14, mdata.DatatypeID==6)
            I_value = mdata[tx_current_id].DataValue.values[0]
            I_std = mdata[tx_current_id].DataSDev.values[0]
        else:
            # No current measurement is reported... what kind of measurement
            # is this?
            # Skip it for now!
            continue

        mn_data = mdata[mdata.Channel.isin(MN_channels)]
        
        rowlist = []
        
        for chan in np.unique(mn_data.Channel):
            chan_data = mn_data[mn_data.Channel==chan]
        
            for _,dat in chan_data.iterrows():    # _ is an index which is not used
                # -------------------------------------------------------------
                # Add actual data
                
                if dc_only:
                    if dat.SeqNum > 0:
                        continue
                
                # create the QuadrupoleKey
                c1 = abem_ls_project.get_electrode_id(dat.APosX, dat.APosY, dat.APosZ, task_id=task_id)
                c2 = abem_ls_project.get_electrode_id(dat.BPosX, dat.BPosY, dat.BPosZ, task_id=task_id)
                p1 = abem_ls_project.get_electrode_id(dat.MPosX, dat.MPosY, dat.MPosZ, task_id=task_id)
                p2 = abem_ls_project.get_electrode_id(dat.NPosX, dat.NPosY, dat.NPosZ, task_id=task_id)

                kwgs = {'A_ID': c1, 'B_ID': c2, 'M_ID': p1, 'N_ID': p2}
                qkey = h5dataset.Quadrupole._get_quadrupolekey(**kwgs)
                qid = h5dataset.Quadrupole.get_quadrupoleid(QuadrupoleKey=qkey)
                if qid is None:
                    err_str = 'Quadrupole with QuadrupoleID {0} does not exist (QuadrupoleKey: {1}).'
                    err_str = err_str.format(qid, qkey)
                    raise ValueError(err_str)                    
                
                timestamp = h5dataset.get_timestamp(dat.Time+tz_string)
                datatype_name = pyabemls.DATATYPES[dat.DatatypeID]['Name']
                kwgs = dict()
                kwgs['MeasureID'] = ds_mid
                kwgs['TimeStamp'] = timestamp
                kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name=datatype_name)
                kwgs['Value'] = dat.DataValue
                kwgs['Stdev'] = dat.DataSDev
                kwgs['SeqNum'] = dat.SeqNum
                kwgs['Masked'] = False
                kwgs['QuadrupoleID'] = qid
                kwgs['SliceID'] = slice_id
                rowlist.append(tuple(kwgs.values()))
                #mid = h5dataset.Measurement.add(append=True, flush=False, **kwgs)

            # Handle current
            kwgs = dict()
            kwgs['MeasureID'] = ds_mid
            kwgs['TimeStamp'] = timestamp
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='I')
            kwgs['Value'] = I_value
            kwgs['Stdev'] = I_std
            kwgs['SeqNum'] = dat.SeqNum
            kwgs['Masked'] = False
            kwgs['QuadrupoleID'] = qid
            kwgs['SliceID'] = slice_id
            rowlist.append(tuple(kwgs.values()))
            #h5dataset.Measurement.add(append=True, flush=False, **kwgs)

            # Handle stacks
            kwgs = dict()
            kwgs['MeasureID'] = ds_mid
            kwgs['TimeStamp'] = timestamp
            kwgs['DataTypeID'] = h5dataset.get_datatypeid(Name='Stacks')
            kwgs['Value'] = dat.MCycles
            kwgs['Stdev'] = np.NaN
            kwgs['SeqNum'] = dat.SeqNum
            kwgs['Masked'] = False
            kwgs['QuadrupoleID'] = qid
            kwgs['SliceID'] = slice_id
            rowlist.append(tuple(kwgs.values()))
            #h5dataset.Measurement.add(append=True, flush=False, **kwgs)

            # Increase the MeasureID by one
            ds_mid += 1

        h5dataset.Measurement.append_rows(rowlist, flush=False)
    
    # Flush Measurement table
    h5dataset.Measurement.node.flush()
    print("Measurements: {0:.2f} s".format((time.perf_counter() - timing_start)))


def choose_acq_session(task_data, ecr_data, task_settings, sessions):
    """Tries to figure out which session to use for the present task and ECR.
     Returns the id of the session to use.

    :param task_data: dataframe
        Pandas dataframe of measurement data
    :param ecr_data: dataframe
        Pandas dataframe of ecr data
    :param task_settings: dict
        Dictionary of session settings as retrieved from the abem_ls_project.
    :param sessions: dataframe
        Pandas dataframe corresponding to the sessions table in the abem_ls_project. May be
        filtered to contain only relevant sessions.
    """
    
    # if there is only one session registered for the task,
    # return that one!
    if sessions is None or len(sessions) == 0:
        raise ValueError('Invalid or empty (None) sessions DataFrame passed...')
    if len(sessions) == 1:
        return sessions['ID'].values[0]
        
    # The following code tries to figure out which session to use, when multiple
    # sessions are registred for the same task.
    # This situation may occur mainly (only?) with manual measurements, where
    # settings have been changed while the task was active, e.g. if parameters
    # have been changed during the electrode contact test, or if the user
    # manually changed settings like max or min current, during the measurement
    # procedure.
    
    # We can store only one set of parameters per task, so we will pick
    # the last one that is registered within or before measurements, assuming 
    # that most measurements were collected with those settings.
    
    # 1) Get time span of measurements and time span of ecr data
    # 2) Filter out any sessions after last measurement / ecr data point
    # 3) Do the combined measurements and ecr span more than one session?
    #       - if no, pick that one and return
    # 4) If the rest are all identical, pick the last and return
    #       - if no, issue warning and continue
    # 5) Do measurements span several sessions?
    #       - if no pick that one and return
    #       - if yes, pick the last one and return.


    # 1) Get time span of measurements and time span of ecr data
    if len(ecr_data) > 0:
        ecr_span = [ecr_data['Time'].min(), ecr_data['Time'].max()]
    else:
        ecr_span = None
    
    if len(task_data) > 0:
        data_span = [task_data['Time'].min(), task_data['Time'].max()]
    else:
        data_span = None
    
    if ecr_span is not None and data_span is not None:
        time_span = [sorted([ecr_span[0], data_span[0]])[0], sorted([ecr_span[1], data_span[1]])[1]]
        # using sorted(...)[0] is a trick to get the smalest time of the
        # two time-strings passed, since np.min(...) does not work with
        # lists of strings. (likewise sorted(...)[1] = max())
    elif ecr_span is None:
        time_span = data_span
    else:
        time_span = ecr_span

    # 2) Filter out any sessions after last measurement / ecr data point
    ecr_sessions = np.array([])
    task_sessions = np.array([])
    if ecr_span is not None:
        # Get any sessions starting before end of ECR data
        ecr_sessions = sessions[sessions['Time']<ecr_span[1]]['ID'].values
        
        # Get any sessions starting before beginning of ECR data
        sessions_before_ecr = sessions[sessions['Time']<ecr_span[0]]['ID'].values
        
        # if there are multiple sessions starting before the ecr data,
        # include only the latest of those session as well as all those starting
        # during the ecr measurements.
        
        if len(sessions_before_ecr) > 1:
            ecr_sessions = [sid for sid in ecr_sessions if not sid in sorted(sessions_before_ecr)[:-1]]
            
    if data_span is not None:
        # get the session ids that actually correspond to measured data
        task_sessions = task_data['SessionID'].unique()

    # Now create the filtered list of ids.
    session_ids = np.union1d(ecr_sessions, task_sessions)

    # 3) Do the combined measurements and ecr span more than one session?
    if len(session_ids) == 1:
        # only one session encompassed by data. Return that one.
        return session_ids[0]

    # 4) If the rest are all identical, pick the last and return
    if identical([task_settings[k] for k in list(task_settings.keys()) if k in session_ids]):
        # They were all identical, return the last id
        return session_ids[-1]
    else:
        # Several sessions with different settings are relevant
        warnings.warn("The task refers to several different sets of acquisition settings! Only one "
                      "will be registered in datastorage (the newest one).")
        # return the last (newest) session
        return session_ids[-1]


def identical(seq):
    """Checks if all members of sequence are identical valued.
    From: http://stackoverflow.com/questions/5073624/in-python-how-do-i-check-to-see-if-keys-in-a-dictionary-all-have-the-same-value
    """
    try:
      it = iter(seq)
      first = next(it)
      return all(i == first for i in it)
    except StopIteration:
      return True