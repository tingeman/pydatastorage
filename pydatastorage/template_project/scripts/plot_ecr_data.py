import pdb
import os.path
import sys
import numpy as np
import matplotlib.pyplot as plt
import dateutil.parser
import dateutil.tz
import datetime as dt
import argparse

import matplotlib as mpl

from matplotlib.dates import num2date, drange, date2num
from matplotlib.dates import MonthLocator, DayLocator, DateFormatter
from matplotlib.dates import MONDAY

from pandas import DataFrame

import pydatastorage.h5io.datastore as datastore


def module_path():
    """Return the path of the current module (filename is stripped away)"""
    def ensure_unicode(s):
        """ensure that string is unicode"""
        if not isinstance(s, unicode):
            encoding = sys.getfilesystemencoding()
            s = unicode(s, encoding)
        return s
            
    def we_are_frozen():
        # All of the modules are built-in to the interpreter, e.g., by py2exe
        return hasattr(sys, "frozen")
    
    if we_are_frozen():
        return os.path.dirname(ensure_unicode(sys.executable))
        
    return os.path.dirname(ensure_unicode(__file__))


# -----------------------------------------------------------------------------
# Just BACKUP
# -----------------------------------------------------------------------------

#def add_ground_temp(ax):
#    bholes = BH.read_boreholes(r'C:\THIN\01_Artek\Data\GroundTemp\Qeqertarssuaq\QEQ-ERT-Soil', calc_daily=True)
#    ax2 = ax.twinx()
#    bholes['QEQ-ERT-Soil'].plot(depths=[0.1], legend=False, ax=ax2,
#                                annotations=False, color='k')
#    
#    ax.set_xlim([735158, 735286])
#    ax.set_ylim([0,1.6])
#    ax.yaxis.set_ticks(np.arange(0,1.4,0.2))
#    ax2.set_ylim([-50,2])
#    ax2.yaxis.set_ticks([0, -5, -10, -15])
#    ax2.axhline(y=0, linestyle='--',color='k')
#    ax.set_ylabel('Electrode Contact Resistance [M$\Omega$]\t\t')
#    ax2.set_ylabel('\t\t\t\t\t\t  Temp @10cm [$^\circ$C]')
#    fh2.axcallbacks.toggletxt.set_text('')
#
#    fh2.show()
    

# -----------------------------------------------------------------------------
# Plot functions
# -----------------------------------------------------------------------------

def plot_individual_electrodes(dataset, limits):
    group = dataset.group
    
    # Get information about dataset epoch
    epoch = dataset.get_time(0)
    if isinstance(epoch, dt.datetime):
        is_date = False
    else:
        is_date = True
    
    if isinstance(limits[0], (str, unicode, dt.datetime, dt.date)):
        # If limits do not contain timestamps, convert...
        limits = ensure_datetime(limits, is_date, epoch.tzinfo)
        limits = timestamp_limits(limits, dataset)
    
    # Get electrode test data
    cond = '(Name=="ECR FocusOne") & (DataTypeID==5) & ' + \
           '(TimeStamp>={0}) & (TimeStamp<{1})'.format(limits[0],limits[1])
    etest = DataFrame(group.SensorProperty.read_where(cond))
    
    # Make plot for individual electrodes
    fh = plt.figure()
    
    # If no data within limits, return
    if len(etest)==0:
        return fh
        
    for eid in np.unique(etest.SensorID):
        ids = etest.SensorID == eid
        y = np.array(etest.Value[ids].values)/1000 # Do it in kOhms
        x = [dataset.get_time(long(d)) for d in etest.TimeStamp[ids]]
        x = date2num(x)
        
        # if no data in series
        if len(x) == 0:
            continue
        
        plt.plot_date(x,y,'-')
        fh.hold(True)
    
    # do annotation/scaling
    ax = plt.gca()
    ax.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d'))
    #ax.xaxis.set_major_locator(DayLocator(interval=7))
    ax.autoscale_view()
    fh.autofmt_xdate()
    
    ax.set_ylabel('Resistance [$\mathsf{k\Omega}$]')
    
    return fh
    
            
def plot_percentiles(dataset, limits):
    group = dataset.group
    
    # Get information about dataset epoch
    epoch = dataset.get_time(0)
    if isinstance(epoch, dt.datetime):
        is_date = False
    else:
        is_date = True
    
    if isinstance(limits[0], (str, unicode, dt.datetime, dt.date)):
        # If limits do not contain timestamps, convert...
        limits = ensure_datetime(limits, is_date, epoch.tzinfo)
        limits = timestamp_limits(limits, dataset)
    
    # Get electrode test data
    cond = '(Name=="ECR FocusOne") & (DataTypeID==5) & ' + \
           '(TimeStamp>={0}) & (TimeStamp<{1})'.format(limits[0],limits[1])
    etest = DataFrame(group.SensorProperty.read_where(cond))

    # make percentile plot
    fh = plt.figure()
    ypct = []
    x = []
    
    # Iterate over all slices in electrode test
    for sid in np.unique(etest.SliceID):
        for row in group.TimeSlice.read_where("SliceID=={0}".format(sid)):
            # Read the apropriate time slice. There is only one, but it is
            # convenient to use the "for" loop formulation.
            
            # add the timestamp (converted to datetime)
            x.append(dataset.get_time(long(row['TimeStamp'])))
            # add the resistance value in kOhms
            y = np.array(etest.Value[etest.SliceID == sid].values)/1000
            # add the percentiles
            ypct.append(np.percentile(y, [0,25,50,75,100]))
    
    # If no data within limits, return
    if len(x)==0:
        return fh
    
    # convert to matplotlib ordinals
    x = np.array(x)
    x = date2num(x)
    # make array for plotting
    ypct = np.array(ypct)
    # plot average
    plt.plot_date(x,ypct[:,2],'-r', lw=2.0)
    plt.hold(True)
    # Plot filled areas corresponding to the percentiles
    plt.fill_between(x,ypct[:,0],ypct[:,4], facecolor='0.9', edgecolor='0.5')
    plt.fill_between(x,ypct[:,1],ypct[:,3], facecolor='0.7', edgecolor='0.5')

    # do annotation/scaling
    ax = plt.gca()
    ax.xaxis.set_major_formatter(DateFormatter('%Y-%m-%d'))
    #ax.xaxis.set_major_locator(DayLocator(interval=7))
    ax.autoscale_view()
    fh.autofmt_xdate()
    
    ax.set_ylabel('Resistance [$\mathsf{k\Omega}$]')
    
    return fh


def plot_percentile_legend():
    fh = plt.figure()
    ypct = np.array([[1.0,3.0,5.0,7.0,9.0],[1.0,3.0,5.0,7.0,9.0]])
    x = np.array([1,2])
    plt.plot(x,ypct[:,2],'-r', lw=2.0)
    plt.hold(True)
    plt.fill_between(x,ypct[:,0],ypct[:,4], facecolor='0.9', edgecolor='0.5')
    plt.fill_between(x,ypct[:,1],ypct[:,3], facecolor='0.7', edgecolor='0.5')
    plt.gca().set_xlim([-5,12])
    plt.gca().set_ylim([-5,15])
    plt.gca().axis('off')

    plt.gca().text(2.25,9, 'Max ECR value', verticalalignment='center', fontsize=12, fontweight='normal')
    plt.gca().text(2.25,7, '75th percentile', verticalalignment='center', fontsize=12, fontweight='normal')
    plt.gca().text(2.25,5, 'Mean ECR value', verticalalignment='center', fontsize=12, fontweight='normal')
    plt.gca().text(2.25,3, '25th percentile', verticalalignment='center', fontsize=12, fontweight='normal')
    plt.gca().text(2.25,1, 'Min ECR value', verticalalignment='center', fontsize=12, fontweight='normal')
    
    return fh
            
            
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
        if months > 12:
            years += months%12
            months = np.remainder(months,12)
        if end.month-months<1:
            years += 1
            months = -(12 - months)
        
#        while end.month-months<1:
#            years -= 1
#            months += end.month - months + 12
#        while end.month-months>12:
#            years += 1
#            months -= 12
        
        start = end.replace(year=end.year-years, 
                            month=end.month-months) - delta

    elif end is None:
        start = ensure_datetime(start, is_date=is_date, tzinfo=tzinfo)
        
        if months > 12:
            years += months%12
            months = np.remainder(months,12)
        if start.month+months>12:
            years += 1
            months = start.month+months-12
        
#        while start.month+months<1:
#            years -= 1
#            months += 12
#        while start.month+months>12:
#            years += 1
#            months -= 12
            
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
                v = mpl.dates.num2date(v)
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

    parser.add_argument('-d', '--datastore', dest='datastore', metavar='<filename>',
                        default='',
                        help='Full file name and path of h5 datastore file.')
                        
    parser.add_argument('-o', '--outpath', dest='outpath', metavar='<path>',
                        default=None,
                        help='Path to directory where figures are saved.')
    
    #parser.add_argument('-f', '--outfile', dest='outfile', metavar='<filename>',
    #                    default=None,
    #                    help='Full path and filename of graphics file to write.')
                        
    parser.add_argument('-s', '--start', dest='start', metavar='<datetime string>',
                        default=None,
                        help='Start date for data plotting.')
    
    parser.add_argument('-e', '--end', dest='end', metavar='<datetime string>',
                        default=None,
                        help='End date for data plotting.')
                        
    return parser.parse_args(args)    
    
# -----------------------------------------------------------------------------
# If run as script
# -----------------------------------------------------------------------------

def plot_default(dataset, end, basename):
    """Default plotting consists of 3 figures:
    - most recent year
    - most recent month
    - most recent two weeks
    """
    
    limits_yr = period2lim(end=end, years=1)
    limits_mo = period2lim(end=end, months=1)
    limits_wk = period2lim(end=end, weeks=2)
    
    fh = plot_percentiles(dataset, limits_yr)
    fh2 = plot_percentiles(dataset, limits_mo)
    fh3 = plot_percentiles(dataset, limits_wk)
    
    fh.savefig(basename+'_ecr_pct_yr.png', dpi=300, orientation='horizontal')
    fh2.savefig(basename+'_ecr_pct_mo.png', dpi=300, orientation='horizontal')
    fh3.savefig(basename+'_ecr_pct_wk.png', dpi=300, orientation='horizontal')
    
    fh = plot_percentile_legend()
    fh.savefig(basename+'_pct_legend.png', dpi=300, orientation='horizontal')
    mpl.pyplot.close(fh)
    
    mpl.pyplot.close('all')
    
    fh = plot_individual_electrodes(dataset, limits_yr)
    fh2 = plot_individual_electrodes(dataset, limits_mo)
    fh3 = plot_individual_electrodes(dataset, limits_wk)
    
    fh.savefig(basename+'_ecr_elec_yr.png', dpi=300, orientation='horizontal')
    fh2.savefig(basename+'_ecr_elec_mo.png', dpi=300, orientation='horizontal')
    fh3.savefig(basename+'_ecr_elec_wk.png', dpi=300, orientation='horizontal')

    mpl.pyplot.close('all')


def main(*args):
        # Ensure no interactive plotting
    mpl.pyplot.ioff()
    
    # Parse possible commandline arguments
    args = parse_arguments(*args)
    
    # Get datastore filename
    fullfile = args.datastore
    if not fullfile:
        # Default to ILU-ERT-01 datastore, if none is given!
        filename = r"ILU-ERT-01.h5"
        filepath = os.path.join(module_path(), '..', 'h5_files')
        fullfile = os.path.join(filepath, filename)

    # Where should output go?
    savepath = args.outpath
    if not savepath:
        savepath = r"."
        
    # Create base output file path and name
    datapath, filename = os.path.split(fullfile)
    basename, ext = os.path.splitext(filename)
    basename = os.path.join(savepath, basename)

    # open the datastore
    dstore = datastore.DataStore(fullfile)
    dataset = dstore.DataSets.ERT_data
    
    # create the limits of the data to plot
    end = args.end
    if end is None:
        end = dt.datetime.utcnow().replace(tzinfo=dateutil.tz.tzutc())
        #end = dt.datetime(2014,5,1,tzinfo=dateutil.tz.tzutc())
    
    start = args.start
    if start is None:
        # do default plotting
        plot_default(dataset, end, basename)
    else:
        # plotting using custom limits
        limits = ensure_datetime([start, end])
        fh = plot_percentiles(dataset, limits)
        fh.savefig(basename+'_ecr_pct.png', dpi=300, orientation='horizontal')
        mpl.pyplot.close(fh)
        fh = plot_percentile_legend()
        fh.savefig(basename+'_pct_legend.png', dpi=300, orientation='horizontal')
        mpl.pyplot.close(fh)
        fh = plot_individual_electrodes(dataset, limits_yr)
        fh.savefig(basename+'_ecr_elec.png', dpi=300, orientation='horizontal')
        mpl.pyplot.close('all')

    
if __name__ == '__main__':
    args = sys.argv
    args.pop(0) # remove script name from arguments
    
    if not args:
        args.append('-h') # call help if no arguments
        
    main(*args)    
