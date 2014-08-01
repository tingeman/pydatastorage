"""Module for parsing ABEM ERIC ohm files."""

from parsers import BaseParser


class Parser(BaseParser):
    name = "ABEM_ERIC_ohm"
    
    def parse(self, eZ_file=None, eWP_file=None, **kwargs):
        print "-"*80
        print "{0} parser invoked.".format(self.name)
        print "-"*80
        print "-- data path: {0}".format(self.data_path)
        print "-- file patterns to match:", self.file_pattern_list
        print "-- {0} files to process.".format(len(self.file_list))
        print " "
        
        # Read eZ and eWP files
        
        # Check if electrodes are already in Sensors table
        
        # If they are not, add them
        
        filecount = 0
        # Parse individual data files
        for filename in self.file_list:
            success = self.parse_file(fileneme, **kwargs)
            if success:
                filecount += 1
        
        print "Finished parsing... {0} files added.".format(filecount)
        return True # If parsing of file was successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        print "   Parsing file: {0}".format(filename)
        
        # Check if file is already in the data store
        
        # If it is, return without doing anything
        
        # Parse instrument parameters... are they inside ohm file?
        # Check if they are identical to previous time slice
        # If they are not, add them as new parameter set
        
        # Parse individual data points and add them to measurements table
        
        # Times must be interpolated from start and end times, assuming all
        # measurements took the same amount of time. 
        
        # There should be a failsafe mode to catch unfinished files, where
        # the end time has not been recorded. In these cases, use e.g. hard
        # coded measurement time of 10 sec, or allow for a default time to be
        # passed from the station.xml file
        
        # From one OHM file from ILULISSAT:
        # (4*60*60+35*60+45)/1625 ~ 10 sec per meassurement
        
        return True