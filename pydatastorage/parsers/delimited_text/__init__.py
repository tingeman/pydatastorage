"""Module for parsing delimited text files.



<parser> group in the xml definition file may contain the following tags:

<timezone>       Specifies the timezone for unaware datetime types (default '+00:00' = UTC time)
<mask_col>       Specifies the colum number (0-based) of the column holding information about 
                 which columns to mask (IS THIS IMPLEMENTED?)
                 NB: PRESENTLY MASKING IS NOT IMPLEMENTED!

The following tags should contain lists describing the SensorTypes and locations of the sensors 
used to measure each column of the file. Each tag must hold a list with one entry per data column
in the file.
X,Y and/or Z coord-tags may be ommitted (will be replaced by zeros).

<SensorType>
<SensorCoordX>
<SensorCoordY>
<SensorCoordZ>
<SensorID>       Contains an id number (integer) of each sensor 
                 (a list, typically [0 ... nsensors-1].

The following tags should contain lists of strings describing the data types of the columns in 
the file. Each tag must hold a list with one entry per data column in the file.

<DataTypeNames>
<DataTypeSymbols>
<DataTypeUnits>
<DataTypeExplanations>

If no DataType information is parsed, all columns will have the DataType 'Value'.

"""


import ipdb as pdb
import io
import chardet
import string
import ast
import io
import re
import time
import warnings
import dateutil.parser
import dateutil.tz
import numpy as np
import pandas as pd
from pydatastorage.parsers import BaseParser

# characters accepted and to-be-deleted from xml input strings
ACCEPTED_CHARS = string.ascii_letters+string.digits+string.punctuation+' '
DELETE_CHARS = ''.join(c for c in map(chr,range(256)) if c not in ACCEPTED_CHARS)
TRANSLATION_TABLE = dict.fromkeys(map(ord, DELETE_CHARS), None)


pandas_read_csv_kwargs=['filepath_or_buffer',
                        'sep',
                        'lineterminator',
                        'quotechar',
                        'quoting',
                        'skipinitialspace',
                        'escapechar',
                        'dtype',
                        'compression',
                        'dialect',
                        'header',
                        'skiprows',
                        'index_col',
                        'names',
                        'prefix',
                        'na_values',
                        'true_values',
                        'false_values',
                        'keep_default_na',
                        'parse_dates',
                        'keep_date_col',
                        'date_parser',
                        'dayfirst',
                        'thousands',
                        'comment',
                        'decimal',
                        'nrows',
                        'iterator',
                        'chunksize',
                        'skipfooter',
                        'converters',
                        'verbose',
                        'delimiter',
                        'encoding',
                        'squeeze',
                        'na_filter',
                        'usecols',
                        'mangle_dupe_cols',
                        'tupleize_cols',
                        'error_bad_lines',
                        'warn_bad_lines',
                        'infer_datetime_format']

                        
def convert_string_list(s):
    """Convert a string containing a list into a list."""
    if not isinstance(s, str):
        return s
    
    s = s.strip()
    
    if not s.startswith('[') or not s.endswith(']'):
        raise ValueError('String is not a list.')
    
    try:
        # Try built-in python parser; treat SyntaxWarning (e.g., from \d) as error
        with warnings.catch_warnings():
            warnings.simplefilter("error", SyntaxWarning)
            s = ast.literal_eval(s)
    except Exception:
        # handle list of unquoted strings, as special case
        s = s.strip('[]')

        if len(s) == 0:
            return []
        else:
            return [v.strip().strip("'\"") for v in s.split(',')]
    return s


def convert_to_number(val, decimal='.'):
    """Convert a string or list of strings to a number or list of numbers.
    The elements of the input list may be mixed strings and numbers. The
    Function will try to convert each item, and just use the original item
    if conversion fails.
    Treats a number as float if it includes a decimal point, and otherwise
    the number is treated as integer."""
    
    def _to_number(s, decimal='.'):
        try:
            if decimal in s:
                if decimal != '.':
                    return float(s.replace(decimal, '.'))
                else:
                    return float(s)
            else:
                return int(s)
        except:
            return s
            
    if isinstance(val, str):
        return _to_number(val, decimal)
    else:
        return list(map(_to_number, val))


def convert_to_bool(val):
    """Convert a string or list of strings to a boolean or list of bools.
    The elements of the input list may be strings representing mixed types. The
    Function will try to convert each item, and just use the original item
    if conversion fails.
    """

    def _to_bool(s):
        if isinstance(val, str):
            try:
                if s in ['True','true']:
                    s = True
                elif s in ['False', 'false']:
                    s = False
            except:
                pass
        return s

    if isinstance(val, str):
        return _to_bool(val)
    else:
        return list(map(_to_bool, val))
    
def strip_quotes(arg):
    """Strip any surrounding quotes from arg if arg is a string. Accepts also a list."""
    
    def _strip_quotes(s):
        s = s.strip()
        if s[-1] == s[0] in ["'", '"']:
            return s.strip().strip("'\"").strip()
        else:    
            return s
        
    if isinstance(arg, str):
        return _strip_quotes(arg)
    else:
        return list(map(_strip_quotes, arg))


def parse_string_input(s):
    """Try converting a string to typical python types, such as:
    - a float
    - a list of floats
    - a string
    - a list of strings
    """

    # try interpreting the string in v as a list
    try:
        s = convert_string_list(s)
    except ValueError:
        pass

    # try converting v (or each item in v if it is a list) to numbers
    try:
        s = convert_to_number(s)
    except:
        pass

    # try converting v (or each item in v if it is a list) to booleans
    try:
        s = convert_to_bool(s)
    except:
        pass


    # Try stripping quotes from any remaining strings
    try:
        s = strip_quotes(s)
    except:
        pass

    return s


def read_file_and_settings(fname, comment=None):
    """Extract key:value pairs from first lines of file
    The key:value pairs must be on a line with ! in the first character position
    The parsing stops when a line is encountered which does not start with ! or
    the specified comment character (default None).
    """

    # TODO: implement automatic encoding detection using: https://jrogel.com/python-3-pandas-encoding-issues/
    #       https://stackoverflow.com/questions/491921/unicode-utf-8-reading-and-writing-to-files-in-python

    # Read the first 200 bytes
    with open(fname, 'rb') as f:
        txt = f.read(15000)

    # Detect the encoding
    chardet_result = chardet.detect(txt)
    print('   - Encoding: {0}   (confidence: {1})'.format(chardet_result['encoding'], chardet_result['confidence']))

    # Now read the whole file using the correct encoding
    with io.open(fname, 'r', encoding=chardet_result['encoding']) as f:
        txtlines = f.read().splitlines()

    # pdb.set_trace()

    settings = {}
    count = 0
    for line in txtlines:
        if comment is not None:
            line = line.split(comment, 1)[0]   # remove anything after first comment sign. Does not handle quotes!
            line = line.strip().lstrip()
        if line.startswith('!'):
            count += 1
            line = line.lstrip('!').strip()
            kv = line.split(':',1)
            if len(kv) == 2:
                settings[kv[0]] = parse_string_input(kv[1])
        elif len(line) == 0:
            count += 1
        elif comment is not None and line.startswith(comment):
            count += 1
        else:
            break

    #if 'skiprows' not in settings:
    #    settings['skiprows'] = count

    buffer = io.StringIO("\n".join(txtlines[count:]))
    buffer.seek(0)    # point to the start of the buffer

    return settings, buffer


class InCompleteParseError(Exception):
    pass

    
class Parser(BaseParser):
    """The delimited_text parser will parse delimited text files using the
    pandas read_csv function. Any pandas.read_csv argument may be used passed
    as a sub-tag in the <parser> group of the definition file.

    For example:
    <delimiter> & </delimiter>
    will set the parser to use &-sign as delimiter.

    The parser will handle quoted values, as well as comma-separated lists of
    values surrounded by square brackets.

    for example:
    <usecols>[1, 2, 3]<usecols>
    will read and parse only columns 1, 2 and 3.

    """

    name = "delimited_text"
    
    def parse(self, **kwargs):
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

    # noinspection PyTypeChecker
    def parse_file(self, filename, **kwargs):
        print("   Parsing file: {0}".format(filename))

        # ---------------------------------------------------------------------
        # Get the filename relative to data_path
        relative_file = filename.replace(self.data_path, '').strip("\\")

        # Always use str for queries and storage
        if self.h5dataset.DataFile.exists('FileName', relative_file):
            if self.h5dataset.DataFile.is_import_complete(FileName=relative_file):
                # File is already parsed, we can just return.
                return False
            else:
                raise InCompleteParseError('Previous attempt at importing this '
                            'file terminated prematurely. '
                            'Aborting file {0}'.format(relative_file))


        # ---------------------------------------------------------------------
        # setup parsing the file with pandas.read_csv

        settings, filebuffer = read_file_and_settings(filename, comment=kwargs['comment'])

        # ---------------------------------------------------------------------
        # setup parsing the file with pandas.read_csv

        # Parse kwargs recieved from the XML file
        for k,v in list(kwargs.items()):
            if isinstance(v, str):
                v = v.translate(TRANSLATION_TABLE)
                v = parse_string_input(v)
            kwargs[k] = v

        # Update with settings read from individual data file
        # Settings from file will override settings from XML
        kwargs.update(settings)

        # Add default values for settings not specified
        defaults = {'header': 0,  # Use first row as header
                    'index_col': None,  # Use first column as index
                    'parse_dates': [0],  # Parse first column as dates
                    'timezone': '+00:00'}  # Assume UTC time
        for dk, dv in list(defaults.items()):
            kwargs[dk] = kwargs.get(dk, dv)  # Use default value if key is not in kwgs

        # Sort out which ones are used for read_csv
        read_csv_kwgs = dict()
        for k, v in list(kwargs.items()):
            if k in pandas_read_csv_kwargs:
                # Add to kwgs
                read_csv_kwgs[k] = v
                kwargs.pop(k)

        # Parse the file
        filebuffer.seek(0)
        data = pd.read_csv(filebuffer, **read_csv_kwgs)
        
        try:
            data.columns = data.columns.str.strip()
        except AttributeError:
            # columns were not labeled with strings
            pass
        
        # First column must be the time column, but may have a different name
        # so rename it...
        data.rename(columns={data.columns[0]: 'Time'}, inplace=True, errors='raise')
        
        # ---------------------------------------------------------------------
        # Get the timezone designator from the xml tag
        tz = kwargs.pop('timezone','+00:00') # assume UTC time if no tz given

        print("   - TimeZone info: {0}".format(tz))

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
        
        # tzinfo is the timezone in which unaware datetimes should be cast.
        # any time zone aware datetimes will DO WHAT???
        #    - probably be represented in the tzinfo timezone in the datastorage...
        
        
        # ---------------------------------------------------------------------
        # Add the data file to the file list in the dataset
        file_id = self.h5dataset.DataFile.add(FileName=relative_file)

        # -----------------------------------------------------------------
        # Add a time slice, if this is a timelapse type

        # The tag defining this data set may be <TimeSeries> or <TimeLapse> (or derived types).
        # If this is a TimeLapse type, add a time slice for each file.

        if hasattr(self.h5dataset, 'TimeSlice'):
            # create parameter list
            ps = [{'Name': 'filename', 
                   'Value': relative_file}]

            psid = None   # Add as a new ParameterSet (gets a new ID)
            for p in ps:
                psid = self.h5dataset.ParameterSet.add(ParameterSetID=psid, **p)
            
            # Prepare and add TimeSlice for this dataset
            start_time = data.iloc[0,0].to_pydatetime()
            
            if start_time.tzinfo is None and self.timeepoch.tzinfo:
                start_time = start_time.replace(tzinfo=tzinfo) 
            
            timestamp = self.h5dataset.get_timestamp(start_time)
            kwgs = dict()
            kwgs['SliceID'] = None # Use next available ID
            kwgs['TimeStamp'] = timestamp
            kwgs['ParameterSetID'] = psid
            
            sid = self.h5dataset.TimeSlice.add(**kwgs)
        else:
            sid = None

        # ---------------------------------------------------------------------
        # Parse individual data points and add them to measurements table
            
        print("   - adding {0} data points.".format(len(data)))
        timing_start = time.perf_counter()
        
        mid = self.h5dataset.Measurement.get_next_id('MeasureID')
        
        # Get list of column ids to iterate over
        col_ids = list(range(len(data.columns)))
        
        # remove mask column from list, if present/given
        mask_col = kwargs.pop('mask_col', None)
        if mask_col is not None:
            try:
                col_ids.pop(col_ids.index(mask_col))
            except ValueError:
                pass
       
        # Remove the first column, which is a datetime column
        col_ids.pop(0)
        
        # get the number of columns (excluding the flag/mask column)
        ncols = len(col_ids)
        

        # ---------------------------------------------------------------------
        # Check and possibly add the data types to the DataTypes table
        
        datatypeid = [0]*ncols
        
        # Should get from file or xml-tags:
        # DataTypeNames, DataTypeUnits, DataTypeSymbols, DataTypeExplanations
        
        # Get default data type from DataType table
        value_type_row = self.h5dataset.h5file.root.DataType.read_where('Name=="Value"')[0]

        # Patch xml parser tags with default values if they are not specified.
        datatype_info = dict(Name=convert_string_list(kwargs.pop('DataTypeNames', '[]')),
                             Symbol=convert_string_list(kwargs.pop('DataTypeSymbols', '[]')),
                             Unit=convert_string_list(kwargs.pop('DataTypeUnits', '[]')),
                             Explanation=convert_string_list(kwargs.pop('DataTypeExplanations', '[]')))

        # Remove any undefined DataType descriptors (ones that were not specified in XML file)
        for k,v in list(datatype_info.items()):
            if len(v) == 0:
                del datatype_info[k]

        if len(datatype_info) == 0:
            datatype_info['Name'] = ['Value' for m in range(ncols)]

        # Get or create the DataTypeIDs
        for ix in range(ncols):
            # For each column, create the keyword argument list to pass.
            dt_kwargs = dict()
            for k,v in list(datatype_info.items()):
                dt_kwargs[k] = v[ix]

            # Now find ID of the DataType or create new datatype in table.
            try:
                datatypeid[ix] = self.h5dataset.get_datatypeid(**dt_kwargs)
            except ValueError as e:
                print("debug: {0}".format(e))
                print("adding new Datatype to DataType table in file")
                datatypeid[ix] = self.h5datastore.DataType.add(**dt_kwargs)

        # ---------------------------------------------------------------------
        # Check and possibly add (if missing) the Sensor information for each column
        
        sensortypeid = [0] * ncols

        # Should get from file or xml-tags:
        # SensorType, SensorCoordX, SensorCoordY, SensorCoordZ

        # Get default data type from DataType table
        defaults = {'SensorType': 'Unspecified', 
                    'SensorCoordX': 0, 
                    'SensorCoordY': 0,
                    'SensorCoordZ': 0,
                    'SensorName': 'NoName'}
        
        # Patch xml parser tags with default values if they are not specified.
        SensorType = kwargs.pop('SensorType', None)
        try:
            SensorType = convert_string_list(SensorType)
            SensorType = strip_quotes(SensorType)
        except:
            SensorType = [defaults['SensorType'] for n in range(ncols)]

        SensorCoordX = kwargs.pop('SensorCoordX', None)
        try:
            SensorCoordX = convert_string_list(SensorCoordX)  
            SensorCoordX = convert_to_number(SensorCoordX)
        except:
            SensorCoordX = [defaults['SensorCoordX'] for n in range(ncols)]

        SensorCoordY = kwargs.pop('SensorCoordY', None)
        try:
            SensorCoordY = convert_string_list(SensorCoordY)
            SensorCoordY = convert_to_number(SensorCoordY)
        except:
            SensorCoordY = [defaults['SensorCoordY'] for n in range(ncols)]

        SensorCoordZ = kwargs.pop('SensorCoordZ', None)
        try:
            SensorCoordZ = convert_string_list(SensorCoordZ)
            SensorCoordZ = convert_to_number(SensorCoordZ)
        except:
            SensorCoordZ = [defaults['SensorCoordZ'] for n in range(ncols)]
        
        SensorName = kwargs.pop('SensorName', None)
        try:
            SensorName = convert_string_list(SensorName)
            SensorName = strip_quotes(SensorName)
        except:
            SensorName = [defaults['SensorName'] for n in range(ncols)]

            

        # Cannot specify SensorID, it is internally assigned by the DataStorage backend.
        # Use instead a sensor property table entry to specify a name or other identification
        # for each sensor (or update sensor table to include a name column.)
        SensorID = kwargs.pop('SensorID', None)
        try:
            SensorID = convert_to_number(SensorID)
        except:
            SensorID = list(range(1,ncols+1))   # we use 1-based indexing for SensorID, most intuitive...
                                          # If 0-based indexing is wanted, IDs can be specified in XML file.


        # Check if there are any sensors in table in file
        nsensors = len(self.h5dataset.group.Sensor)

        if nsensors == 0:
            # if no:
            # Add all sensors in one go!

            # Should consider implementing automatic conversion of coordinates...

            # Add all Sensors to Sensors table
            added = 0
            for id in range(ncols):
                sid = SensorID[id]
                self.h5dataset.Sensor.add(SensorID=sid,
                                          SensorName=SensorName[id],
                                          SensorType=SensorType[id],
                                          CoordX=SensorCoordX[id],
                                          CoordY=SensorCoordY[id],
                                          CoordZ=SensorCoordZ[id],
                                          flush=False)
                added += 1
            self.h5dataset.h5file.flush()
            print("   - Added {0} sensors to SensorEntity table".format(added))

        elif nsensors > 0:
            # if yes:

            # Check that each Sensor is present and correctly named
    
            added = 0
            for id in range(ncols):
                sid = SensorID[id]
                r = self.h5dataset.group.Sensor.read_where('SensorID=={0}'.format(sid))
                
                if not r:
                    # If no sensor was found, add the sensor to the file.
                    self.h5dataset.Sensor.add(SensorID=sid,
                                          SensorName=SensorName[id],
                                          SensorType=SensorType[id],
                                          CoordX=SensorCoordX[id],
                                          CoordY=SensorCoordY[id],
                                          CoordZ=SensorCoordZ[id],
                                          flush=False)
                    added += 1
                    
                elif not (r[0]['SensorType'].decode() == SensorType[id] and             #      and all properties match...)
                          np.allclose(r[0]['CoordX'], SensorCoordX[id]) and
                          np.allclose(r[0]['CoordY'], SensorCoordY[id]) and
                          np.allclose(r[0]['CoordZ'], SensorCoordZ[id])):
                    raise ValueError('SensorsEntities do not match sensor definitions (SensorID: {0}). Aborting!'.format(sid))
                    
            self.h5dataset.h5file.flush()
                    
            if added >= 1:
                print("   - Added {0} sensors to SensorEntity table".format(added))    
            else:
                print("   - All Sensors are present in SensorEntity table.")

        
        
        if True: # THIS IS THE NEW CODE, SUBMITTING ALL MEASUREMENTS AT ONCE
            
            # get the original column names for data columns:
            column_names = data.columns[col_ids].values
            
            # Generate MeasureIDs for each measurement in dataframe
            data.insert(0,'MeasureID', range(mid, mid+np.uint(len(data))))   # need to specify uint to avoid conversion to float 

            # HOW do we handle timezones here... 
            # if unaware, we should ensure it is correctly converted to UTC time 
            # taking into account the specified timezone
            # Finally what is passed to get_timestamp should be unaware but UTC.
            
            if data['Time'].dt.tz is None:
                # If the times are timezone naive (no time zone information included...)
                data['Time'] = data['Time'].dt.tz_localize(tz=tzinfo) # localize to timezone specified in xml settings
            
            # convert to UTC and remove timezone information
            data['Time'] = data['Time'].dt.tz_convert(tz=None)

            # Check for data before registered epoch
            if any(data['Time']<self.h5dataset.timeepoch):
                early_id = data[data['Time']<self.h5dataset.timeepoch].index
                early_count = len(early_id)
                print('   - WARNING: {0} measurements timestamped before the epoch specified. They will be discarded.'.format(early_count))
                data = data.drop(index=early_id)
                
            # check for non-increasing times
            backward_id = data[data['Time'].diff()<np.timedelta64(0)].index
            if any(backward_id):
                print('   - WARNING: Timestamps are not monotonously increasing. ')
                print('              Disregarding datapoints that represent backwards timestepping.')
                ndata = len(data)
                while len(backward_id)>0:
                    data = data.drop(index=backward_id)
                    backward_id = data[data['Time'].diff()<np.timedelta64(0)].index
                print('              Removed {0} datapoints.'.format(ndata-len(data)))
            
            
            if any(data.dtypes[2:] != float):
                # Some data columns were not properly read as float values
                # This may happen if there is a bad measurement, e.g. replaced by '---'
                # So entire column is read as strings
                # column 0 is MeasureID
                # column 1 is Time stamp
                # so [2:] refers to all data columns
                bad_col_ids = (data.dtypes != float)[2:]
                bad_cols = data.columns[2:][bad_col_ids].values.tolist()
                print('   - WARNING: Some columns not imported as floats: {0}'.format(bad_cols))
                print('              Trying to convert and coerce (replace by NaNs)...')
                data[bad_cols] = data[bad_cols].apply(pd.to_numeric, errors='coerce')
                
                
            # Restructure data to database format (one measurement/sensor per row)
            df = pd.melt(data, id_vars=['MeasureID', 'Time'], var_name='SensorID', value_name='Value')
            # The original column names are now in a new column called 'SensorID'
            
            # Replace the original column names by actual SensorIDs
            substitutions = dict(zip(column_names, SensorID))
            
            # Use map instead of replace to avoid downcasting warnings
            df['SensorID'] = df['SensorID'].map(substitutions)
            # Validate mapping completeness
            if df['SensorID'].isna().any():
                missing = df.loc[df['SensorID'].isna(), 'SensorID']
                raise ValueError(f"Unmapped SensorID names encountered: {sorted(set(missing.astype(str)))}")
            df['SensorID'] = df['SensorID'].astype('int32')
            
            # sort rows by time and SensorID etc
            df.sort_values(by=['Time', 'MeasureID', 'SensorID'], inplace=True)
           
            # create new column with DataTypeIDs
            df['DataTypeID'] = df['SensorID']    # Copy the SensorIDs
            substitutions = dict(zip(SensorID, datatypeid))   # prepare dictionary for replacements
            # Use map instead of replace to avoid downcasting warnings
            df['DataTypeID'] = df['DataTypeID'].map(substitutions)
            # Validate mapping completeness
            if df['DataTypeID'].isna().any():
                missing_dt = df.loc[df['DataTypeID'].isna(), 'SensorID']
                raise ValueError(f"Missing DataTypeID for SensorIDs: {sorted(set(missing_dt.astype(int)))}")
            df['DataTypeID'] = df['DataTypeID'].astype('uint16')  # do actual replacement
            
            # Add remaining columns
            df['Stdev'] = np.nan
            df['SeqNum'] = 0
            df['Masked'] = False
            # TODO: Implement masking functionality, masks read from data file...
            
            # now calculate the timestamp
            df['TimeStamp'] = self.h5dataset.get_timestamp(df['Time'].values)

            class TimeDifference:
                def __init__(self, timedelta=None, t1=None, t2=None, timeunit='s'):
                    self.timeunit = timeunit
                    if timedelta is not None:
                        self.timedelta = np.timedelta64(timedelta, timeunit)
                    elif (t1 is not None) and (t2 is not None):
                        self.timedelta = np.timedelta64(t2-t1, self.timeunit)
                    else:
                        return
                    self.split()
                    
                def split(self):
                    self.sign = 1
                    self.days = self.timedelta.item().days
                    self.hours = self.timedelta.item().seconds//3600
                    self.minutes = np.mod(self.timedelta.item().seconds,3600)//60
                    self.seconds = np.mod(np.mod(self.timedelta.item().seconds,3600),60)
                    if self.days < 0:
                        self.sign = -1
                        self.hours = np.abs(self.hours - 24)
                        self.minutes = np.abs(self.minutes - 60)
                        self.seconds = np.abs(self.seconds - 60)
                        self.days = self.days + 1
                        
                def __str__(self):
                    if self.days != 0:
                        outstr = '{0}d {1:02.0f}:{2:02.0f}:{3:02.0f}'.format(self.days, 
                                                                             self.hours, 
                                                                             self.minutes,
                                                                             self.seconds)
                                     
                    else:
                        outstr = '{0:02.0f}:{1:02.0f}:{2:02.0f}'.format(self.hours, 
                                                                        self.minutes,
                                                                        self.seconds)
                  
                    if self.sign == -1:
                        outstr = 'negative (t1>t2) ' + outstr
                        
                    return outstr
                                     

            # check for overlap with already registered data
            first_new_timestamp = df['TimeStamp'][0]
            old_data = pd.DataFrame(self.h5dataset.Measurement.node.read_where('TimeStamp >= first_new_timestamp'))
            old_data['Time'] = self.h5dataset.get_time(old_data['TimeStamp'].values)
            
            if len(old_data)>0:
                # so we have overlapping data points
                print('   - WARNING: New file TimeStamps overlap with TimeStamps in database.')
                
                # calculate human readable overlap
                #max_overlap = np.timedelta64(old_data['TimeStamp'].max()-first_new_timestamp, self.h5dataset.timeunit)
                #days = max_overlap.item().days
                #hours = max_overlap.item().seconds//3600
                #minutes = np.mod(max_overlap.item().seconds,3600)//60
                #seconds = np.mod(np.mod(max_overlap.item().seconds,3600),60)
                max_overlap = TimeDifference(t2=old_data['TimeStamp'].max(), 
                                             t1=first_new_timestamp,
                                             timeunit=self.h5dataset.timeunit)
                                            
                print('              Ovelap is {0}'.format(max_overlap))
                
                # is overlap so small it could be due to a timezone offset?
                if (max_overlap.days == 0) and (max_overlap.hours <= 12):
                    print('              ==> Could overlap be due to timezone offset error?  !!!')
                
                # discard overlapping data
                ndata = len(df)
                on = ['TimeStamp', 'SensorID', 'DataTypeID']
                df = (df.merge(old_data[on], on=on, how='left', indicator=True).query('_merge == "left_only"').drop(columns='_merge'))
                # This method discards only data points that exist in the database
                # In this way HOBO data, that is merged from multiple loggers,
                # can be added from multiple files with identical timestamps
                # as long as SensroIDs are different between the files.
                print('              {0} datapoints skipped due to overlapping TimeStamps, SensorIDs and DataTypeIDs.'.format(ndata-len(df)))
                
                if df.empty:
                    print("   - All data points in this file already exist in the database. Skipping.")
                    self.h5dataset.DataFile.set_import_complete(file_id, True)  # To avoid re-processing this file again
                    self.h5dataset.h5file.flush()
                    return False

            # report time between last database measurement and first measurement to be added
            #last_stored_row = pd.DataFrame(self.h5dataset.Measurement.node.read(-1))
            
            if self.h5dataset.Measurement.node.nrows >= 1:
                last_stored_row = self.h5dataset.Measurement.node.read(-1)
                time_lapse = TimeDifference(t2=df['TimeStamp'].values[0], 
                                            t1=last_stored_row['TimeStamp'][0], 
                                            timeunit=self.h5dataset.timeunit)
                
                print('   - {0} is the time-difference between last point in db and first new point.'.format(time_lapse))
                if time_lapse.sign <= 0:
                    print('   - Negative time-difference: CHECK FOR TIMEZONE OFFSET ERROR!'.format(time_lapse))
                
            column_order = self.h5dataset.Measurement._description.keys()
            
            rowlist = list(df[column_order].itertuples(index=False, name=None))
            mid = self.h5dataset.Measurement.append_rows(rowlist)
            
            print('   - {0} measurements added.'.format(len(df)))
            
            mid = mid + np.uint(1)   # need to specify that 1 is an unsigned integer
                                     # otherwise the result is converted to a float
            
            
        else:    # THIS IS THE OLD CODE, ITERATING OVER EVERY ROW
            # iterate over the rows
            for ix in range(len(data)):
                
                # -----------------------------------------------------------------
                # Parse measurement time
                mtime = data.iloc[ix,0].to_pydatetime()

                # If timezone unaware, add the timezone information
                if mtime.tzinfo is None and self.timeepoch.tzinfo:
                    mtime = mtime.replace(tzinfo=tzinfo) 

                try:
                    timestamp = self.h5dataset.get_timestamp(mtime)
                except:
                    print('COULD NOT CONVERT TIME TO TIMESTAMP ({0}), skipping...'.format(mtime))
                    continue
                
                # -----------------------------------------------------------------
                # Get mask of this row, if present
                
                # pdb.set_trace()
                #
                # mask = [False]*ncols
                # if mask_col is not None:
                #     try:
                #         mask = data.iloc[ix,mask_col]
                #     except:
                #         pass
                #
                # # Presently three types of masking is implemented
                # # mask column may contain a boolean or a string:
                # # bool : Determines wether entire row is masked or not
                # # 'm' : masks the entire row of data
                # # 'm[0,1,2]' : masks column 0,1 and 2
                #
                # if isinstance(mask, (str, unicode)):
                #     # Now parse the mask code...
                #     # steal from my boreholes module!
                #
                #     mask = mask.strip().lower()
                #     if mask == '':
                #         mask = [False]*ncols
                #     elif mask == 'm':
                #         mask = [True]*ncols
                #     elif mask[0] == 'm':
                #         # convert to list of integers
                #         masked_col_ids = parse_string_list(mask[1:])
                #         masked_col_ids = convert_to_number(masked_col_ids)
                #
                #         # set the mask values
                #         mask = [False]*ncols
                #         for cid in masked_col_ids:
                #             mask[cid] = True

                # iterate over each column
                for iz, iy in enumerate(col_ids):
                    # -------------------------------------------------------------
                    # Now add each data point to Measurements
                    kwgs = dict()
                    kwgs['SensorID'] = SensorID[iz]   # range(ncols)[iz]
                    kwgs['MeasureID'] = mid
                    kwgs['TimeStamp'] = timestamp 
                    kwgs['DataTypeID'] = datatypeid[iz]
                    kwgs['SeqNum'] = 0
                    
                    try:
                        kwgs['Value'] = np.float(data.iloc[ix, iy])
                    except:
                        kwgs['Value'] = -9999
                        kwgs['Masked'] = True
                    
    #                mask = False
                    
                    ## PT we only handle boolean here, meaning mask
                    ## Eventually, should
                    #kwgs['Masked'] = mask[iy]

                    # sid is always None for TimeSeries types
                    # sid is SliceID number for TimeLapse types
                    kwgs['SliceID'] = sid
                    
                    mid = self.h5dataset.Measurement.add(append=True, 
                                                         flush=False, **kwgs)
                
                # Increase the MeasureID by one
                mid += 1

        # ---------------------------------------------------------------------    
        # Flush Measurement table
        self.h5dataset.Measurement.node.flush()
        
        print("   - Timing info: {0:.2f} s".format((time.perf_counter() - timing_start)))
        self.h5dataset.DataFile.set_import_complete(file_id, True)
        self.h5dataset.h5file.flush()
        print(" ")
        
        return True
        
        