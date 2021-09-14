import numpy as np
import re
import glob
import os, os.path
import datetime as dt
import dateutil.parser, dateutil.tz
import pdb


from .ABEMinstruments import parse_trigger_response


class ParseError(Exception):
    pass


def split_comments(line, sep):

    l = re.split('[{0}]'.format(sep), line, 1)
    if len(l) == 1:
        return l[0], ''
    else:
        return l[0], l[1]



class ECR_file(object):
    """docstring for ECRresult"""
    def __init__(self, filename):
        self.name = 'ECR'
        self.filename = filename
        self.start_time = None
        self.end_time = None
        self.data = []

        self.parse_file()


    def parse_file(self):
        """Method to do the actual parsing of the file

        """
        if os.stat(self.filename).st_size==0:
            raise ParseError('The file is empty.')
            
        with open(self.filename, 'r') as f:
            s = f.readline()
            
            # Here we parse the starting time
            time_string = s.split('Test initiated ')
            if len(time_string) == 1:
                raise ParseError('File dos not contain start time on first line.')
            else:
                time_string = time_string[1]

            # This line corrects a mistake in a single file...
            time_string = time_string.replace('()','')                
                
            # the file uses non-standard timezone designation (UTX-XX:XX)
            # convert this to the standard designation -XX:XX
            time_string = time_string.replace('(UTC','').replace(')','')
            
            try:
                self.start_time = dateutil.parser.parse(time_string.strip())
            except:
                raise ParseError('Could not parse start time')
            
            if self.start_time.utcoffset() is None:
                # If datetime is timezone unaware, assume utc-time
                self.start_time = self.start_time.replace(
                                                    tzinfo=dateutil.tz.tzutc())
            
            # Set up the dtype for the structured array
            names = ['eid','R','I','V','err','stacks','time']
            formats = ['i4','f8','f8','f8','f8','i4','object']
            dtype = dict(names = names, formats=formats)

            data = []

            # loop over remaining lines in file
            for line in f:
                l, c = split_comments(line, '#')
                # Now l contains the electrode id and the resistance (in kOhm)
                # while c contains the complete unparsed response from SAS.
                # Except for last line in file, which holds only a comment
                # containing the end time of the measurements.

                if len(l) > 0:
                    # split at whitespace, comma and semicolon
                    li = re.split(r'[\s,;]+',l.strip())

                    # parse the line
                    try:
                        d = parse_trigger_response(c)
                        tup = (int(li[0]), float(li[1])*1000., d['I'], d['V'],
                               d['err'], d['stacks'], self.start_time)
                        #print tup
                        data.append(tup)
                    except:
                        # here we should parse possible error messages?
                        #continue
                        tup = (int(li[0]), np.nan, np.nan, np.nan,
                               np.nan, np.nan, self.start_time)
                        data.append(tup)


            # Now construct the structured array with all the electrode information.
            self.data = np.array(data, dtype=dtype)
                        
            # Last line holds the end of test time in the comment.
            time_string = c.split(': Electrode test terminated.')[0]

            # This line corrects a mistake in a single file...
            time_string = time_string.replace('()','')                
                
            # the file uses non-standard timezone designation (UTX-XX:XX)
            # convert this to the standard designation -XX:XX
            time_string = time_string.replace('(UTC','').replace(')','')
            
            try:
                self.end_time = dateutil.parser.parse(time_string)
            except:
                # end time is not present, or badly formatted
                # this will result in an estimated 10 sec measurement interval.
                pass
            
            if self.end_time and self.end_time.utcoffset() is None:
                # If datetime is timezone unaware, assume utc-time
                self.end_time = self.end_time.replace(
                                                    tzinfo=dateutil.tz.tzutc())
            
            if self.data.shape[0]>0 and self.start_time:
                if self.end_time:
                    delta_t = (self.end_time-self.start_time)/(self.data.shape[0]-1)
                else:
                    # assuming 10 second measurement interval if end_time is
                    # not recorded.
                    delta_t = dt.timedelta(seconds=10)
                    
                for ix in np.arange(self.data.shape[0]):
                    self.data['time'][ix] = self.data['time'][ix]+ix*delta_t
                    if self.data['time'][ix].utcoffset() is None:
                        # If datetime is timezone unaware, assume utc-time
                        self.data['time'][ix] = self.data['time'][ix].replace(
                                                    tzinfo=dateutil.tz.tzutc())
                        
                    
    def __iter__(self):
        for d in self.data:
            yield d
        

def read_ECR_files(path, name='*ECR*.txt', exclude=[], excludefunc=lambda f: False):
    """Read all ECR data files in specified directory, and return a list
    of ECR_data objects, one for each file encountered.
    
    path:         Path to the directory that should be read (the function does
                      not process sub directories recursively)
    name:         File name pattern that should be matched. May contain
                      wildcards recognizable by 'glob'. default: ' 
    exclude:      List of file names that should be excluded (full path and name)
    excludefunc:  A function that takes the full path and name as argument and
                      returns True if the file should be excluded.
    """

    # Get list of files in path where filename contains string ECR and has
    # extension .txt. it is an iterator
    files = glob.iglob(os.path.join(path,name))

    #f_list = []
    f_dict = {}

    for f in files:
        if f in exclude:
            continue
        if excludefunc is not None and excludefunc(f):
            continue
        try:
            #f_list.append(ECR_file(f))
            ecr = ECR_file(f)
            f_dict[ecr.start_time] = ecr
        except:
            pass

    #return f_list
    return f_dict


