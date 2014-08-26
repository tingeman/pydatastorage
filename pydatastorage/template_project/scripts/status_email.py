import argparse
import dateutil.parser
import dateutil.tz
import datetime as dt
import matplotlib.dates
import numpy as np
import os.path

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

import pydatastorage.h5io as h5io

import pdb


def create_body(DataSet, limits):
    
    # Get information about dataset epoch
    epoch = DataSet.get_time(0)
    if isinstance(epoch, dt.datetime):
        is_date = False
    else:
        is_date = True
    
    start, end = limits
    
    if isinstance(limits[0], (str, unicode, dt.datetime, dt.date)):
        # If limits do not contain timestamps, convert...
        limits = ensure_datetime(limits, is_date, epoch.tzinfo)
        limits = timestamp_limits(limits, DataSet)
    
    body = """
{0} status:
{1}--------

Period: {2} to {3} (one week)
Newest slice registered: {4}, {5}, {6} datapoints.

Statistics for the past week:
Number of slices:           {7}
Number of slices pr. day:   {8}
Number of Measurements:     {9}
Number of SensorProperties: {10}


    """
    
    row = DataSet.TimeSlice.node.read(-1)
    
    SliceTime = DataSet.get_time(row['TimeStamp'][0])
    
    parameter_list = DataSet.ParameterSet.get(row['ParameterSetID'])
    protocol = None
    for p in parameter_list:
        if p['Name'] == 'Sequence':
            protocol = p['Value']
            break
    
    #protocol = DataSet.ParameterString.node.read_where(
    #                    'ParameterSetID=={0}'.format(row['ParameterSetID']) + 
    #                    ' & Name=="Sequence"',
    #                    field='Value')
    
    n_data = len(np.unique(DataSet.Measurement.node.read_where(
                                        'SliceID=={0}'.format(row['SliceID'][0]),
                                        field='MeasureID')))
    
    cond = '(TimeStamp>={0}) & (TimeStamp<{1})'.format(limits[0],limits[1])
    n_slices = len(DataSet.TimeSlice.node.get_where_list(cond))
    
    n_meas = len(np.unique(DataSet.Measurement.node.read_where(cond, field='MeasureID')))
    
    n_prop = len(DataSet.SensorProperty.node.get_where_list(cond))
    
    
    
    args = [DataSet.name,
            len(DataSet.name)*'-',
            start,
            end,
            SliceTime,
            protocol,
            n_data,
            n_slices,
            n_slices/(np.diff(limits)[0]/24/3600),
            n_meas,
            n_prop]
    
    body = body.format(*args)
    
    return body


def send_mail(email_list, subject, body, send=True):
    msg = MIMEMultipart()    
    sender = 'thomas@i-n.dk'
    subject = "Weekly station status"

    msg['From'] = sender
    msg['To'] = ';'.join(email_list)
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain'))
    text=msg.as_string()
    
    if send:
        # Send the message via our SMTP server SSL protocol
        # THIS DOES NOT AUTHENTICATE CORRECTLY... DUE TO VIRUS SCAN???
        #s = smtplib.SMTP_SSL('mail.dtu.dk', 465, timeout=10)
        #print "Created the connection."
        #s.login('thin', 'XXXX')
        #print "Logged in successfully."
    
        # Setup using STARTTLS
        # THIS IS BLOCKED BY McAfee virsusscan
        #s = smtplib.SMTP('mail.dtu.dk', 587)
        #print "Created the connection."
        #smtpserver.ehlo()
        #smtpserver.starttls()
        #smtpserver.ehlo()
        #print "Sent starttls command"
        #s.login('thin', 'XXXX')
        #print "Logged in successfully."
    
        # gmail setup
        # THIS WORKS
        s = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        s.login('thomas@i-n.dk', '24HWStin')
    
        s.sendmail(sender,address_book, text)
        s.quit()   
    else:
        print text

      
# -----------------------------------------------------------------------------
# Time handling functions
# -----------------------------------------------------------------------------
            
def timestamp_limits(limits, dataset):
    """Convert limits list to list of timestamps.
    
    Parameters
    ----------
    limits : list datetime or date objects
        List of two datetime or date objects. The type of object accepted
        depends on the type of epoch in the datastore file. This will also
        dictate whether datetime objects should be time zone aware or not.
        
    dataset : h5io BaseDataSet subclass
        Instantiated BaseDataSet subclass pointing to an open datastore file.
        
    Returns
    -------
    result : list of timestamps
        List of two integers representing timestamps compatible with the
        dataset specified in the call.
    """
    if dataset is None:
        raise ValueError('dataset must be a valid h5io DataSet object.')
    
    return [dataset.get_timestamp(v) for v in limits]

    
def period2lim(start=None, end=None, years=0, months=0, weeks=0, is_date=False, tzinfo=dateutil.tz.tzutc()):
    """Return a limits list [start, end] based on number of years, months or 
    weeks, and start or end date.
    """
    
    delta = dt.timedelta(days=weeks*7)
    
    if start is None:
        end = ensure_datetime(end, is_date=is_date, tzinfo=tzinfo)
        while end.month-months<1:
            years -= 1
            months += 12
        while end.month-months>12:
            years += 1
            months -= 12
        
        start = end.replace(year=end.year-years, 
                            month=end.month-months) - delta

    elif end is None:
        start = ensure_datetime(start, is_date=is_date, tzinfo=tzinfo)
        while start.month+months<1:
            years -= 1
            months += 12
        while start.month+months>12:
            years += 1
            months -= 12
            
        end = start.replace(year=start.year+years, 
                            month=start.month+months) + delta

    # If order is wrong, reverse before returning
    if start < end:
        return [start, end]
    else:
        return [end, start]
    

    
def ensure_datetime(value, is_date=False, tzinfo=dateutil.tz.tzutc()):
    """Convert Value to datetime.datetime or datetime.date object.
    
    Parameters
    ----------
    value : numeric, string, datetime.date or datetime.datetime
        The value to change into datetime object. May be an iterable of
        the mentioned objects.
        
    is_date : Boolean (default False)
        Flag whether to treat the value as a date instead of a datetime.
    
    tzinfo : datetime.tzinfo
        Information about the time zone of the object, if it is not included in
        the value. if is_date is True the tzinfo is ignored. If value is a 
        string representation including time zone, tzinfo will be ignored.
        If tzinfo is None, the result will be time zone unaware. Otherwise, the 
        resulting datetime object will be cast with the specified tzinfo object. 
        Default is dateutil.tz.tzutc() corresponding to UTC time.
    
    Returns
    -------
    
    result : datetime.date or datetime.datetime
        Depending on the value of is_date.
    """
    
    if value is None:
        return value
    
    # make sure value is iterable
    is_single_value = False
    if (isinstance(value, (str, unicode)) or not hasattr(value, '__iter__')):
        value = [value]
        is_single_value = True

    for ix, v in enumerate(value):
        if isinstance(v, (str, unicode)):
            # This a string, convert to datetime
            v = dateutil.parser.parse(v, yearfirst=True, dayfirst=True)
        else:
            # if isinstance(v, (int, float, np.int, np.float, np.float32, np.float64)):
            try:
                # This a matplotlib ordinal, convert to datetime
                v = matplotlib.dates.num2date(v)
            except (ValueError, TypeError):
                pass
        
        if isinstance(v, (dt.datetime)):
            if is_date:
                # This is a datetime, but should be a date, reduce...
                v = v.date()
            else:
                if v.tzinfo is None:
                    # value is time zone unaware, cast it with tzinfo
                    v = v.replace(tzinfo=tzinfo)
                else: 
                    # value is time zone aware, don't do anything.
                    pass
        else:
            if not is_date and isinstance(v, dt.date):
                # This is a date, but should be a datetime, create...
                v = dt.datetime(v.year,v.month,v.day, tzinfo=tzinfo)
        
        if not isinstance(v, (dt.datetime, dt.date)):
            raise TypeError("Dates should be either ordinals, date "
                            "or datetime objects ({0}).".format(v))
        else:
            value[ix] = v
    
    # Return value according to what was passed
    if is_single_value:
        return value[0]
    else:
        return value
    

# -----------------------------------------------------------------------------
# If run as script
# -----------------------------------------------------------------------------

def parse_arguments(*args):
    parser = argparse.ArgumentParser()

    parser.add_argument('-d', '--datastore', dest='datastores', 
                        metavar='<filename>', default='', nargs='+',
                        help='Filename is the full file name and path of h5 '
                             'datastore file(s).')
                        
    parser.add_argument('-r', '--recepient', dest='recepients', 
                        metavar='<x@y.z>', default='', nargs='+',
                        help='Recepient e-mail address.')
                        
    parser.add_argument('-s', '--start', dest='start', metavar='<datetime string>',
                        default=None,
                        help='Start time for calculating stats. Default is '
                             ' end minus one week.')
    
    parser.add_argument('-e', '--end', dest='end', metavar='<datetime string>',
                        default=None,
                        help='End time for calculating stats. Default is now.')
    
    return parser.parse_args(args)   


def main(*args):    
    # Parse possible commandline arguments
    args = parse_arguments(*args)    
    
    # create the limits of the data to plot
    end = args.end
    start = args.start
    
    if end is None:
        end = dt.datetime.utcnow().replace(tzinfo=dateutil.tz.tzutc())
        end = end.replace(microsecond=0)
    else:
        end = ensure_datetime(end)

    if start is None:
        # default to one week
        start = end - dt.timedelta(days=7)
    else:
        start = ensure_datetime(start)
    
    limits = [start, end]

    body = ""
    for fullfile in args.datastores:
        # open the datastore
        try:
            dstore = h5io.datastore.DataStore(fullfile)
        except:
            pdb.set_trace()
            continue

        path, name = os.path.split(fullfile)
        body += "-"*50 # (len(name)+1)
        body += "\n{0}:\n".format(name)
        body += "-"*50 # (len(name)+1)
        body += "\n\n"

            
        for dsname in dstore.DataSets.group._v_children.keys():
            body += create_body(dstore.DataSets.__dict__[dsname], limits)
    
    if args.recepients:
        send_mail(args.recepients, 'Weekly station status', body, send=False)


if __name__ == '__main__':
    args = sys.argv
    args.pop(0) # remove script name from arguments
    
    if not args:
        args.append('-h') # call help if no arguments

    main(*args)
    
    
    