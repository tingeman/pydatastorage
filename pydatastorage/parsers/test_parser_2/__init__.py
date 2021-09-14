"""Test parser module. Just showing the functionality of a parser."""

from pydatastorage.parsers import BaseParser

#print "test_parser module was loaded."

class Parser(BaseParser):
    def parse(self, eZ_file=None, eWP_file=None, **kwargs):
        print(" ")
        print("-- test_parser_2.Parser.parse function was called.")
        print("-- data path: {0}".format(self.data_path))
        print("-- file patterns to match:")
        if self.file_pattern_list:
            for fpat in self.file_pattern_list:
                print("   {0}".format(fpat))
        else:
            print("   (No patterns in list)")
            
        print("-- filenames:")
        if self.file_list:
            for fname in self.file_list:
                self.parse_file(fname, **kwargs)
        else:
            print("   (No files in list)")
            
        print("-- H5DataSetGroup type: {0}".format(self.h5dataset._type))
        print("-- KeyWord arguments:")
        if kwargs:
            for k,v in list(kwargs.items()):
                print("   {0}: {1}".format(k,v))
        else:
            print("   (No arguments passed)")

        print(" ")
        
        return True # If parsing of file was successful
                    # otherwise return false or raise an exception...
                    # Consider rolling back any committed changes, before returning
                    # from a failing parse call...
    
    def parse_file(self, filename, **kwargs):
        print("   {0}".format(filename))