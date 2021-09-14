
from lxml import etree

import pdb
from . import config
from . import h5io
from . import parsers

class BaseTagProcessor(object):
    def __init__(self, element, h5datastore=None, group=None, processchildren=True, **kwargs):
        self.element = element
        self.h5datastore = h5datastore
        if h5datastore is not None:
            self.h5file = h5datastore.h5file
        else:
            self.h5file = None
            
        self.group = group
        if processchildren:
            self.process_children(**kwargs)
    
    def process_children(self, SETTINGS=config.Config(), **kwargs):
        for c in self.element.iterchildren():
            if not c.tag == etree.Comment:
                if hasattr(self, c.tag):
                    # If tag is known to this TagProcessor, call the method.
                    getattr(self, c.tag)(c, **kwargs)
                elif c.tag in TagProcessors:
                    # otherwise see if other TagProcessors are known, call it if found.
                    TagProcessors[c.tag](c, self.h5datastore, 
                                            self.group, 
                                            SETTINGS=SETTINGS,
                                            **kwargs)
                else:
                    print('Unknown tag <{0}> encountered, nothing done'.format(c.tag))
                
    def testtag(self, element, **kwargs):
        """Do something with the present tag."""
        raise NotImplementedError('No tags are implemented in tha BaseTagProcessor.')


class DataStorageTagProcessor(BaseTagProcessor):
    def __init__(self, element, h5datastore=None, group=None, **kwargs):
        super(DataStorageTagProcessor, self).__init__(element, None, None, False, **kwargs)
        
        # Get the datastorage filename and expand the path
        node = self.element.find('h5filename')
        if node is None:
            raise ValueError('h5filename tag must be specified in DataStorage group')
            
        self.h5filename = config.expand_variable(node.text, config.SETTINGS['paths'])
        self.element.remove(node)

        # Process non-required tags
        for tag in ['h5filetitle']:
            node = self.element.find(tag)
            if node is not None:
                setattr(self, tag, node.text)
                self.element.remove(node)
            else:
                setattr(self, tag, None)
        
        # Now open or create the h5 file and process the children
        with h5io.DataStore(self.h5filename, self.h5filetitle) as self.h5datastore:
            self.group = self.h5datastore.root
            self.h5file = self.h5datastore.h5file
            self.process_children(**kwargs)
        
    def station(self, element, **kwargs):
        # Here we should handle writing station info to file, if it is not
        # already present
        print("Processing <station> tag ... not doing anything yet!")
        pass
    
    
class DataSetsTagProcessor(BaseTagProcessor):
    def __init__(self, element, h5datastore=None, group=None, **kwargs):
        super(DataSetsTagProcessor, self).__init__(element, h5datastore, group, False, **kwargs)
        
        self.group = group.DataSets
        
        # Now process the children
        self.process_children(**kwargs)

class BaseDataSetTagProcessor(BaseTagProcessor):
    def __init__(self, element, h5datastore=None, group=None, **kwargs):
        super(BaseDataSetTagProcessor, self).__init__(element, h5datastore, group, False, **kwargs)
        self.name = ''
        self.description = ''
        self.SRID = ''
        self.timeepoch = None
        self.timeunit = 's'
        
        node = self.element.find('name')
        if node is None:
            raise ValueError('name tag must be specified for each dataset.')
        self.name = node.text
        self.element.remove(node)
        
        node = self.element.find('description')
        if node is not None:
            self.description = node.text
            self.element.remove(node)

        node = self.element.find('SRID')
        if node is not None:
            self.SRID = node.text
            self.element.remove(node)
            
        self.path = '/'.join([group._v_pathname, self.name])

        kwgs = dict()
        for tag in ['description', 'SRID', 'timeepoch', 'timeunit']:
            node = self.element.find(tag)
            if node is not None:
                setattr(self, tag, node.text)
                self.element.remove(node)
        
        dataset_creator = h5io.DataSetRegistry[self.element.tag+'DataSet']
        
        self.h5dataset = dataset_creator(self.h5file,
                                         path=self.path,
                                         title=self.description,
                                         SRID=self.SRID,
                                         timeepoch=self.timeepoch,
                                         timeunit=self.timeunit)
        
        self.group = self.h5file.get_node(self.path)
                
        self.process_children(h5dataset=self.h5dataset, **kwargs)

    def instrument(self, element, **kwargs):
        # Here we should handle writing instrument info to file, if it is not
        # already present
        print("Processing <instrument> tag ... not doing anything yet!")
        pass


        
#class TimeSeriesTagProcessor(BaseTagProcessor):
#    def __init__(self, element, h5file=None, group=None, **kwargs):
#        raise NotImplementedError('TimeSeriesTagProcessor is not implemented yet.')
#
#class TimeLapseTagProcessor(BaseTagProcessor):
#    def __init__(self, element, h5file=None, group=None, **kwargs):
#        raise NotImplementedError('TimeLapseTagProcessor is not implemented yet.')        
#        
#class ERTTimeLapseTagProcessor(BaseTagProcessor):
#    def __init__(self, element, h5file=None, group=None, **kwargs):
#        self.element = element
#        self.h5file = h5file
#        self.name = ''
#        self.description = ''
#        self.SRID = ''
#        self.timeepoch = None
#        self.timeunit = 's'
#        
#        node = self.element.find('name')
#        if node is None:
#            raise ValueError('name tag must be specified for each dataset.')
#        self.name = node.text
#        self.element.remove(node)
#        
#        node = self.element.find('description')
#        if node is not None:
#            self.description = node.text
#            self.element.remove(node)
#
#        node = self.element.find('SRID')
#        if node is not None:
#            self.SRID = node.text
#            self.element.remove(node)
#            
#        self.path = '/'.join([group._v_pathname, self.name])
#
#        kwgs = dict()
#        for tag in ['description', 'SRID', 'timeepoch', 'timeunit']:
#            node = self.element.find(tag)
#            if node is not None:
#                setattr(self, tag, node.text)
#                self.element.remove(node)
#        
#        self.h5dataset = h5io.ERTTimeLapseDataSet(h5file,
#                                              path=self.path,
#                                              title=self.description,
#                                              SRID=self.SRID,
#                                              timeepoch=self.timeepoch,
#                                              timeunit=self.timeunit)
#        
#        self.group = h5file.getNode(self.path)
#                
#        self.process_children(h5dataset=self.h5dataset, **kwargs)
#        
##   def parser(self, element):
##       # Here we should handle a call to the appropriate data file parser
##       print "Processing <parser> tag ... not doing anything yet!"
##       pass
#
#    def instrument(self, element, **kwargs):
#        # Here we should handle writing instrument info to file, if it is not
#        # already present
#        print "Processing <instrument> tag ... not doing anything yet!"
#        pass


class ParserTagProcessor(BaseTagProcessor):
    """ParserTagProcessor will process the following tags in the <parser> group:
        <parser_name>:   The name of the parser that will be invoked
        <data_path>:     The path to the data to parse
        <file_pattern>:   The pattern of files to match

    All remaining tags will be converted into a recursive dictionary, and
    passed as keyword arguments when the parser.parse method is invoked.

    Example:
    <test>
        <test2> abc </test2>
        <test3> def </test3>
    </test>

    will be converted to:
    kwgs = {'test': {'test2':'abc', 'test3':'def'}}

    [NB: Check that this discription is accurate!]
    """

    def __init__(self, element, h5datastore=None, group=None, h5dataset=None, **kwargs):
        # Call the parent class init method, but don't process lower level tags.
        super(ParserTagProcessor, self).__init__(element, h5datastore, group, False, **kwargs)
        
        self.h5dataset = h5dataset
        
        # Get the name of the parser
        node = self.element.find('parser_name')
        if node is None:
            raise ValueError('<parser_name> tag must be specified in <parser> group.')
        self.parser_name = node.text
        self.element.remove(node)
        
        # Get the data_path to process
        node = self.element.find('data_path')
        if node is None:
            raise ValueError('<data_path> tag must be specified in <parser> group.')
        self.data_path = node.text
        self.element.remove(node)
        
        # Get file patterns to process
        node = self.element.findall('file_pattern')
        if node is None:
            self.file_pattern(['*.*'])
        else:
            self.file_pattern_list = []
            for n in node:
                self.file_pattern_list.append(n.text)
                self.element.remove(n)
        
        # all remaining arguments are put in a recursive dictionary
        # and passed as keyword arguments to the parser.
        if self.element.getchildren():
            #kwargs = recursive_dict(self.element)[1]
            kwgs = config.etree_to_config(self.element)['parser']
        else:
            kwgs = {}
        
        if ('parserdir' not in kwargs['SETTINGS'].paths or 
                        not kwargs['SETTINGS'].paths.parserdir):
            lookin_paths = []
        elif isinstance(kwargs['SETTINGS'].paths.parserdir, str):
            lookin_paths = [kwargs['SETTINGS'].paths.parserdir]
        else:
            lookin_paths = kwargs['SETTINGS'].paths.parserdir
        
        try:
            Parser = parsers.get_parser(self.parser_name, lookin_paths)
        except ImportError as e:
            pdb.set_trace()
            print("parser error: ", e)
            return
            
        if Parser:
            p = Parser(self.file_pattern_list, 
                       self.data_path,
                       h5datastore,
                       h5dataset,
                       kwargs['SETTINGS'])
        
        p.parse(**kwgs)


# This dictionary should somehow automatically be updated with the possible tags 
# and ProcessorClasses.
# The only unique thing about the ERTTimeLapseTagProcessor, is that it instantiates
# the H5ERTTimeLapseGroup class. Other dataset types should instatiate other 
# Group classes. It would be nice if this could somehow be automated, maybe
# somewhat like the "parsers" plugin system...
TagProcessors = dict(
            datastorage = DataStorageTagProcessor,
            datasets = DataSetsTagProcessor,
            TimeSeries = BaseDataSetTagProcessor,
            TimeLapse = BaseDataSetTagProcessor,
            ERTTimeLapse = BaseDataSetTagProcessor,
            parser = ParserTagProcessor
            )        
#TagProcessors = dict(
#            datastorage = DataStorageTagProcessor,
#            datasets = DataSetsTagProcessor,
#            TimeSeries = TimeSeriesTagProcessor,
#            TimeLapse = TimeLapseTagProcessor,
#            ERTTimeLapse = ERTTimeLapseTagProcessor,
#            parser = ParserTagProcessor
#            )        