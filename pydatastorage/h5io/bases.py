import os.path
import ipdb as pdb
import numpy as np
import datetime as dt   
import dateutil.parser
#from tomlkit import key
import tables

from . import datastore
    
#------------------------------------------------------------------------------
# PyDatastorage abstract BaseTable definitions
#------------------------------------------------------------------------------
    
class BaseTable(object):
    """Base Table class intended for subclassing for specific tables.
    Handles creation and/or opening of a table in a hdf5 file using the
    pytables interface. It is meant for use as part of the h5io subpackage of 
    the pydatastorage package for storing geo-oriented data series in the form
    of timeseries or timelapse series.
    """
    
    # CLASS VARIABLES  --------------------------------------------------------
    _name = ''  # Name of the table in the h5file. Override in subclasses.
    #_type = None
    _title = ''  # Title of the table in the h5file. Override in subclasses.
    _description = dict()  # Column specification. Override in subclasses.
    _add_returns = None  # Name of parameter returned after adding a row.
                         # Override in subclasses.
    _indices = [] # List of names of columns that should have indices!
    _complevel = 6 # Default compression level for tables
    _complib = 'zlib' # Default compression library for tables
    _expectedrows = 10000 # Default number of expected rows in final table
    
    # METHODS  ----------------------------------------------------------------
    def __init__(self, group=None, parent=None):
        """Create a Table or open an existing table.

        Parameters
        ----------
        group : tables.group.Group
            A group in an open pytables hdf5 file. If the group contains a table
            with the name specified in self._name, this table will be opened and
            referenced by the new class instance. If the table does not exist,
            it will be created, and the new table referenced by the new class 
            instance.

        parent : h5io.bases.DataSet  (or decendant)
            Pointer to the data set class instance containing this table 
            class instance.
        
        Notes
        -----
        If overriding the __init__ method, Subclasses of BaseTable should call 
        the __init__ method of BaseTable, using the function 'super'. 
        Specifically this call must be done before accessing the _description 
        attribute, as this will be updated to reflect any columns defined in any
        parent class of the current subclass. See method _expand_description for
        further information.
        """
        self.parent = parent
        self.group = group
        self.node = None
        
        # expand the _description dictionary with keys from parent classes
        self._expand_description()
        
        if self._name in self.group._v_children:
            # Reference existing table ...
            self.node = self.group._v_children[self._name]
        else:
            # ... or create new table, if it does not exist.
            self.create()
    
    def _expand_description(self):
        """Walk the mro (method resolution order) tree backwards and update the 
        _description dict. Effectually, this searches the tree of inheritance
        from base class through all levels of subclasses, and adds all defined 
        columns to the _description dict. Columns defined in parent classes, are
        thus overridden by columns (with identical names) defined in subclasses.
        
        Notes
        -----
        Any keys with value None when walk is completed is removed. This
        functionality can be used to remove columns defined in a parent class
        but not needed in the subclass.
        """
        new_descr = dict()
        # Walk the mro tree in reversed order and add key-value pairs
        # to the dict
        for cls in reversed(self.__class__.__mro__):
            if hasattr(cls, '_description'):
                new_descr.update(cls._description)
        
        # Remove any keys with value None from the final dict.
        for k, v in list(new_descr.items()):
            if v is None:
                new_descr.pop(k)
        
        # Set the instance variable
        self._description = new_descr
        
        
    def create(self):
        """Create the table in the hdf5 file group referenced by the instance.
        """
        if not self._description:
            raise ValueError('The table must have some columns. Please populate'
                             ' the _description class attribute.')
         
        if not self._name:
            raise ValueError('The table must have a name. Please populate'
                             ' the _name class attribute.')
        
        # define compression filters
        filters = tables.Filters(complevel=self._complevel, 
                                 complib=self._complib)
                                 
        # create the table
        #print "##### expected_rows: {0} #####".format(self._expectedrows)
        self.node = self.group._v_file.create_table(self.group, self._name,
                                                   self._description, 
                                                   self._title,
                                                   filters=filters,
                                                   expectedrows=self._expectedrows)
        
        # add fixture date if available
        if hasattr(self,'_fixture') and self._fixture:
            for r in self._fixture:
                kwargs = dict(list(zip(self.node.cols._v_colnames, r)))
                self.add(**kwargs)
        
        # Create any index specified
        for col in self._indices:
            self.node.cols.__dict__[col].create_csindex()
        
    def clear(self):
        """Clear the table (remove all rows). This is presently accomplished by
        deleting and recreating the entire table.
        """
        self.node.remove()
        self.create()
        self.group._v_file.flush()
    
    def add(self, append=True, flush=True, **kwargs):
        """Add (append) a row to the table.
        
        The add method may be overridden in subclasses, e.g. to add checks for
        specific arguments. It is encuraged to call the BaseTable.add method
        through the 'super' function to perform the actual add/append operation.
        
        Parameters
        ----------
        append : boolean (default True)
            Flag indicating if the row should be appended to the table or not.
            (method returns the filled row if append=False).
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the add
            (append) operation. In case of many add operations in a loop, flush
            may be invoked only after the loop to reduce disk access.
            
        kwargs : key=value pairs
            Keys are the names of columns/fields to populate, values are the 
            corresponding values to assign to the column/field. Keys not
            corresponding to columns in the table will be ignored.
            
        Returns
        -------
        1) If append is False, the method returns the populated 
            row (tables.tableextension.Row) which can be further manipulated
            by the caller, who must remember to eventually append the row.
            
        2) If self._add_returns is a string (or unicode), the method returns the value of the
            field with this name.
            
        3) Otherwise the value of self._add_returns is returned.
        """
        row = self.node.row
        # iterate over the columns of the table, and add the corresponding key
        # value pairs from kwargs, if they exist.
        cols = self.node.cols._v_colnames
        for k in cols:
            if k in kwargs:
                row[k] = kwargs[k]
        
        # append and flush if requested.
        if append:
            row.append()
            if flush:
                # Flush all write operations to file
                self.node.flush()
        else:
            return row
        
        if isinstance(self._add_returns, str):
            return kwargs[self._add_returns]
        else:
            return self._add_returns

    def append_rows(self, rowlist, flush=True):
        """Append multiple rows to the table.
        
        The add_rows method may be overridden in subclasses, e.g. to add checks for
        specific arguments. It is encuraged to call the BaseTable.add_rows method
        through the 'super' function to perform the actual add/append operation.
        
        Parameters
        ----------
        row_list: list of tuples (required)
            List of tuples containing values of each column of the table.
            Elements must be ordered correctly, corresponding to the column
            order of the table, and values for all columns must be specified.
            Retrieve the number of columns and the order in which they occur
            from the tables _description property.
            
        flush : boolean (default True)
            Flag indicating if the table should be flushed after the append
            operation. In case of many append operations in a loop, flush
            may be invoked only after the loop to reduce disk access.
           
        Returns
        -------
        1) If self._add_returns is a string containing a name of a column in
           the table, the element from this column on the last row of the table
           is returned. If the table contains no rows, None is returned.
            
        2) Otherwise the value of self._add_returns is returned.        
        
        """
        
        if len(rowlist[0]) != len(self.node.cols._v_colnames):
            errstr = 'Each entry in rowlist must have {0} elements, in this order: {1}'.format(len(self.node.cols._v_colnames),
                                                                                               self.node.cols._v_colnames)
            raise ValueError(errstr)
        
        rowarray = np.array(rowlist)
        
        
        # These checks should be implemented in sub-classes
        
        #if any(np.isnan(rowarray[:,0])):
        #    raise ValueError('MeasureID must not contain NaN values')
        
        #if not all(np.diff(rowarray[:,0].astype(np.uint))>=0):
        #    # this test will also catch nan values, which will result
        #    # the diff not being larger than 0
        #    raise ValueError('MeasureIDs must be monotosly increasing')

        #if any(np.isnan(rowarray[:,1])):
        #    raise ValueError('TimeStamps must not contain NaN values')
        
        #if not all(np.diff(rowarray[:,1].astype(np.uint))>=0):
        #    # this test will also catch nan values, which will result
        #    # the diff not being larger than 0
        #    raise ValueError('TimeStamps must be monotosly increasing')

        # append and flush if requested.
        self.node.append(rowlist)
        if flush:
            # Flush all write operations to file
            self.node.flush()
        
        
        if self._add_returns in self.node.cols.__dict__:
            if len(self.node)>0:
                return self.node.cols.__dict__[self._add_returns][-1]
            else:
                return None
        else:
            return self._add_returns
        
    def update(self):
        """Update a row of the table with new values.
        
        May be implemented by subclasses.
        """
        raise NotImplementedError()
    
    def delete(self):
        """Delete a row of the table.
        
        May be implemented by subclasses.
        """
        raise NotImplementedError()

    def __len__(self):
        """Return the number of rows in the table."""
        return len(self.node)
       
    def exists(self, key, value, table=None):
        """Check for existence of a certain value in a specific column of a 
        table.
        
        Parameters
        ----------
        key : string or unicode
            The name of the column to search.
        value : string  or  numeric  or boolean  depending on column
            The value to look for.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
        
        Returns
        -------
        flag : boolean
            True if the value is found, False if it is not found.
        """
        
        # Ensure value is str for string columns (PyTables expects str for queries)
        if isinstance(value, bytes):
            value = value.decode('utf-8')
        
        # For string values, use Python-based search to avoid numexpr string handling issues
        if isinstance(value, str):
            # Remove control characters for safety
            import re
            value = re.sub(r'[\x00-\x1F\x7F]', '', value)
            
            # Use direct column access instead of get_where_list for strings to avoid numexpr
            if table is None:
                target_table = self.node
            else:
                target_table = table
                
            try:
                # Read the column data and compare in Python
                column_data = target_table.col(key)
                for row_value in column_data:
                    if isinstance(row_value, bytes):
                        row_str = row_value.decode('utf-8')
                    else:
                        row_str = row_value
                    if row_str == value:
                        return True
                return False
            except Exception as e:
                print(f"ERROR: Could not read column {key}: {e}")
                return False
        else:
            # For non-string values, use PyTables queries (numexpr works fine for numbers)
            condition = '{0} == {1}'.format(key, value)
            
            # perform the lookup
            if table is None:
                try:
                    ix = self.node.get_where_list(condition)
                except NotImplementedError:
                    # if this is Int64Col or other column type not supported in
                    # conditions, do it in pure python
                    return value in self.node.col(key)
            else:
                try:
                    ix = table.get_where_list(condition)
                except NotImplementedError:
                    # if this is Int64Col or other column type not supported in
                    # conditions, do it in pure python
                    return value in table.col(key)
            
            return len(ix) > 0

    def get_next_id(self, key, table=None):
        """Return the next available id for the specified index column, by
        adding one to the maximum value stored in the column.
        
        Parameters
        ----------
        key : string  or  unicode
            The name of the index column.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
            
        Notes
        -----
        The maximum value is assumed to be the value in the specified index
        column of the last row of the table. This assumption significantly 
        decreases the time needed to complete the method call, because only one
        row has to be accessed. If a max of the column is to be performed, the
        whole column must be read into memory, and the max calculated. The
        timing will increase with table size and thus affects performance.
        Another option is to keep a completely sorted index of the column, and
        access the last value in the index to retrieve the maximum value.
        However, at the moment indexing of UInt64Col and Int64Col is not
        possible.
        """
        if table is None:
            table = self.node

        # is the flush necessary?
        # table.flush()

        if len(table)>0:
            return table.cols.__dict__[key][-1] + +np.uint(1)
            #return np.max(table.cols.__dict__[key])+1
        else:
            return np.uint(0)
            
    def get_max_id(self, key, table=None):
        """Return the maximum value of the id in the specified index column.
        
        Parameters
        ----------
        key : string  or  unicode
            The name of the index column.
        table : tables.table.Table object  (default None)
            The table to search. if None is specified, this table will be used.
        """
        if table is None:
            table = self.node

        # is the flush necessary?
        # table.flush()

        if len(table)>0:
            return np.max(table.cols.__dict__[key])
        else:
            raise ValueError('No rows in table.')

            
#------------------------------------------------------------------------------
# PyDatastorage abstract BaseTable definitions
#------------------------------------------------------------------------------
    
class BaseTimeStampedTable(BaseTable):
    """Base Table class intended for subclassing for specific tables.
    Handles creation and/or opening of a table in a hdf5 file using the
    pytables interface. It is meant for use as part of the h5io subpackage of 
    the pydatastorage package for storing geo-oriented data series in the form
    of timeseries or timelapse series.
    """
    
    # METHODS  ----------------------------------------------------------------
    def __init__(self, group=None, parent=None):
        """Create a Table or open an existing table.

        Parameters
        ----------
        group : tables.group.Group
            A group in an open pytables hdf5 file. If the group contains a table
            with the name specified in self._name, this table will be opened and
            referenced by the new class instance. If the table does not exist,
            it will be created, and the new table referenced by the new class 
            instance.

        parent : h5io.bases.DataSet  (or decendant)
            Pointer to the data set class instance containing this table 
            class instance.
        
        Notes
        -----
        If overriding the __init__ method, Subclasses of BaseTable should call 
        the __init__ method of BaseTable, using the function 'super'. 
        Specifically this call must be done before accessing the _description 
        attribute, as this will be updated to reflect any columns defined in any
        parent class of the current subclass. See method _expand_description for
        further information.
        """
        
        super(BaseTimeStampedTable, self).__init__(group, parent)
        
        # Get needed attributes from the group.
        self.timeepoch = dateutil.parser.parse(
                                self.group._v_attrs['timeepoch'])
        self.timeunit = self.group._v_attrs['timeunit']
        
        
#------------------------------------------------------------------------------
# BaseGroup definition
#------------------------------------------------------------------------------

class BaseGroup(object):
    """Defines and creates/opens a TimeSeriesDataSet."""
    _type = 'BaseGroup' # Describes the type of Node
    _nodes = dict() # holds name and class of the child nodes (groups or tables)
                    # of the dataset as key value pairs.
    _title = "TitelOfGroup" # Holds the title of the group to be created/opened
    
    def __init__(self, h5file=None, group=None, name="", path="", parent=None):
        """Create or open a DataSet.

        Parameters
        ----------
        h5file : tables.file.File object (must be open)
            An open pytables file object representing a hdf5 file. If a group 
            is passed, the h5file may be omitted.
            
        group : tables.group.Group
            A DataSet group in an open pytables hdf5 file. The group
            and contained tables will be opened and referenced by the new class 
            instance.
            
        name : string
            Name of the DataSet. If the name parameter is passed, 
            the class instance will look for a group with this name hanging
            under the group specified in the group parameter. If such a group is
            present, the DataSet will be configured to point the the
            respective tables of this group. If it does not exist, the group and
            tables will be created.
            
        path : string
            If the group parameter is not specified, the path parameter is used
            to determine the location of the dataset (in this case the name
            parameter is not used). path must specify the full path to the
            dataset. If it does not exist, corresponding groups and tables will
            be created.
        
        title : string
            The title of the data set group to be registered in the hdf5 file.
        """

        # Set instance variables
        self.h5file = h5file
        self.group = group
        self.path = path
        if name:
            self._name = name
        self.parent = parent
        
        # If only a group is passed, get the file reference
        if not h5file and self.group:
            self.h5file = self.group._v_file
        
        # If a h5file path and file is passed, but no group,
        # try to open the group referenced by path, or create it
        # if it does not exist.
        if path and self.h5file and not group:
            if path in self.h5file:
                self.group = self.h5file.get_node(path)
            else:
                self.create()
        
        # If a group and a name is passed, see if 'name' is the name of a 
        # sub-group of group. If it is, let self.group point to the sub-group.
        # If it does not exist, create it.
        if self.group and self._name:
            try:
                self.group = self.group._v_children[self._name]
            except KeyError:
                self.create()
                
        # If at this point we have a valid group, read its properties
        # and possibly instantiate sub-groups
        if self.group:
            self.path = self.group._v_pathname
            self.title = self.group._v_attrs['TITLE']
            if self.group._v_attrs['type'] != self._type:
                raise TypeError('The group exists but has wrong type! '
                                '({0})'.format(self.group._v_attrs['type']))
            
            # get or create any subnodes to the group.
            self.instantiate_subnodes()

        else:
            raise IOError('The group does not exist and could not be created!')
    
    def instantiate_subnodes(self):
        """Look in children of the hdf5 group and instantiate any known
        sub groups (pt only DataSets are handled). Then when everything found
        in the file (and known to us) has been instantiated, iterate the
        class _nodes attribute and instantiate anything not yet existing.
        """
        
        # First handle any existing children by iterating over all the 
        # children of the group
        for cname, child in list(self.group._v_children.items()):
            if 'type' in child._v_attrs:
                # If the child has a type attribute...
                dataset_type = child._v_attrs['type']
                if dataset_type in DataSetRegistry:
                    # ... and the type is in the DataSetRegistry
                    # instantiate that DataSet class.
                    cls = DataSetRegistry[dataset_type]
                    setattr(self, cname, cls(group=self.group, 
                                         name=cname,
                                         parent=self))

        # Now handle anything in _nodes attribute which is not already
        # instantiated
        for clsname, cls in list(self._nodes.items()):
            if not hasattr(self, clsname):
                # Instantiate, if the attribute does not already exist.
                setattr(self, clsname, cls(group=self.group, parent=self))
        
    
    def create(self):
        """Create a group in the hdf5 file referenced by the class instance, 
        based on the path or group+name stored in self. Then create appropriate 
        tables in that group.
        """
        
        if self.group and self._name:
            self.group = self.h5file.create_group(self.group, self._name,
                                                 self._title)
        elif self.path:
            if self.path in self.h5file:
                raise ValueError('Group already exists!')
            
            path_to_parent, group_name = os.path.split(self.path)
            
            self.group = self.h5file.create_group(path_to_parent, group_name,
                                                 self.title)
        
        
        self.group._v_attrs.type = self._type

            
#------------------------------------------------------------------------------
# BaseDataSet definition
#------------------------------------------------------------------------------

DataSetRegistry = dict() 
# The DataSetRegistry dictionary will hold any subclass of BaseDataSet that is
# defined and imported in the h5io library.


class BaseDataSetMetaClass(type):
    """This MetaClass for BaseDataSet handles registering any subclass which
    is defined in the DataSetRegistry. This is done so that when opening a
    hdf5 datastore file, the datastore or BaseGroup class can automatically
    load/instantiate any DataSets already present in the file.
    
    Solution found here: http://stackoverflow.com/questions/5189232/how-to-auto-register-a-class-when-its-defined
    """
    def __new__(cls, clsname, bases, attrs):
        # Define the new class object
        newclass = super(BaseDataSetMetaClass, cls).__new__(cls, clsname, 
                                                            bases, attrs)
        # Add it to the registry
        DataSetRegistry[newclass.__name__] = newclass
        # Return the new class object
        return newclass
        
        
class BaseDataSet(object, metaclass=BaseDataSetMetaClass):
    """Defines and creates/opens a TimeSeriesDataSet."""
    _type = 'BaseDataSet' # Describes the type of data set
    _tables = dict() # holds name and class of the tables of the dataset as
                     # key value pairs.
    _timeunit_multiplier = dict(us=1e-6,
                                ms=1e-3,
                                s=1.,
                                m=60.,
                                h=3600.,
                                d=86400.)

    def __init__(self, h5file=None, group=None, name="", path="", title="", parent=None, timeepoch=None, timeunit=None, SRID=None):
        """Create or open a DataSet.

        Parameters
        ----------
        h5file : tables.file.File object (must be open)
            An open pytables file object representing a hdf5 file. If a group 
            is passed, the h5file may be omitted.
            
        group : tables.group.Group
            A DataSet group in an open pytables hdf5 file. The group
            and contained tables will be opened and referenced by the new class 
            instance.
            
        name : string
            Name of the DataSet. If the name parameter is passed, 
            the class instance will look for a group with this name hanging
            under the group specified in the group parameter. If such a group is
            present, the DataSet will be configured to point the the
            respective tables of this group. If it does not exist, the group and
            tables will be created.
            
        path : string
            If the group parameter is not specified, the path parameter is used
            to determine the location of the dataset (in this case the name
            parameter is not used). path must specify the full path to the
            dataset. If it does not exist, corresponding groups and tables will
            be created.
        
        title : string
            The title of the data set group to be registered in the hdf5 file.
        
        timeepoch : string  or datetime.datetime object
            The base time for the data set. All TimeStamps represent the number
            of time units (us, ms, s, hours, minutes or days) elapsed since the
            time epoch. If a string is passed, it must be parseable by
            dateutil.parser.parse.
            
        timeunit : string  (length 2 character)
            The time unit used to track the time elapsed since the epoch.
            Must be one of ['us', 'ms', 's', 'h', 'm', 'd']. 
            
        SRID : string  (default 'EPSG:4326')
            The spatial reference id of the data set given as a string, e.g.
            'epsg:32622' for UTM Zone 22N WGS84. All coordinates (e.g. of
            sensor locations) should be converted to match, before storing.
            This conversion is not yet automated, but should be easily
            implemented using pyproj. The SRID parameter defaults to 
            'EPSG:4326' corresponding to standard lat/lon WGS84. Does not
            specify height system.
        
        Notes
        -----
        It is recommended to use a timezone-offset aware UTC time (by definition
        has no dst) for the timeepoch of the dataset. This can be done by 
        specifying a string like "2000-01-01 00:00:00+00:00".
        
        It should be up to the user to apply the final timezone formatting,
        depending on the context of the presentation of the data.
        """

        self.h5file = h5file
        self.group = group
        self.path = path
        self.name = name
        self.title = title
        self.timeepoch = None
        self.timeunit = timeunit
        self.timezone_offset = None
        self.SRID = SRID
        self.parent = parent
        
        if self._type and self._type == 'BaseDataSet':
            self._type = self.__class__.__name__
        
        if timeepoch is not None:
            if isinstance(timeepoch, str):
                #self.timeepoch = dateutil.parser.parse(timeepoch)
                self.timeepoch = np.datetime64(timeepoch)
            elif isinstance(timeepoch, dt.datetime):
                self.timeepoch = np.datetime64(timeepoch)
            elif isinstance(timeepoch, np.datetime64):
                self.timeepoch = timeepoch
            
            else:
                raise TypeError('Unknown timeepoch type')
        
        if timeunit in ['us', 'ms', 's', 'm', 'h', 'D']:
            self.timeunit = timeunit
        elif timeunit in ['', None]:
            self.timeunit = 's'
        else:
            raise ValueError('Unknonwn time unit specification')
        
        if not h5file and self.group:
            self.h5file = self.group._v_file
        
        if path and self.h5file and not group:
            if path in self.h5file:
                self.group = self.h5file.get_node(path)
            else:
                self.create()
        
        if self.group and self.name:
            try:
                self.group = self.group._v_children[self.name]
            except KeyError:
                self.create()
                
        if self.group:
            self.path = self.group._v_pathname
            self.title = self.group._v_attrs['TITLE']
            if self.group._v_attrs['type'] != self._type:
                raise TypeError('The group exists but has wrong type! '
                                '({0})'.format(self.group._v_attrs['type']))

            if self.SRID is not None:
                if self.SRID and self.group._v_attrs['SRID'] != self.SRID:
                    raise TypeError('The group exists but SRIDs do not match! '
                              '(file: {0})'.format(self.group._v_attrs['SRID']))
            else:
                self.SRID = self.group._v_attrs['SRID']
            
            if self.timeepoch is not None:
                #if (dateutil.parser.parse(self.group._v_attrs['timeepoch']) != self.timeepoch):
                if (np.datetime64(self.group._v_attrs['timeepoch']) != self.timeepoch):
                    raise ValueError('The group exists but timeepochs do not match! '
                                '(file: {0})'.format(self.group._v_attrs['timeepoch']))
            else:
                timeepoch = self.group._v_attrs['timeepoch']
                self.timeepoch = np.datetime64(timeepoch)
                #self.timeepoch = dateutil.parser.parse(timeepoch)
                
            if self.timeunit:
                if self.group._v_attrs['timeunit'] != self.timeunit:
                    raise TypeError('The group exists but timeunits do not match! '
                                '(file: {0})'.format(self.group._v_attrs['timeunit']))
            else:
                self.timeunit = self.group._v_attrs['timeunit']

            for n, t in list(self._tables.items()):
                setattr(self, n, t(group=self.group, parent=self))
        else:
            raise IOError('The group does not exist and could not be created!')
    
    def create(self):
        """Create a group in the hdf5 file referenced by the class instance, 
        based on the path or group+name stored in self. Then create appropriate 
        tables in that group.
        """
        
        if self.group and self.name:
            self.group = self.h5file.create_group(self.group, self.name,
                                                 self.title)
        elif self.path:
            if self.path in self.h5file:
                raise ValueError('Group already exists!')
            
            path_to_parent, group_name = os.path.split(self.path)
            
            self.group = self.h5file.create_group(path_to_parent, group_name,
                                                 self.title)
        
        self.group._v_attrs.type = self._type
        
        if self.SRID:
            self.group._v_attrs['SRID'] = self.SRID
        else: 
            self.group._v_attrs['SRID'] = 'EPSG:4326'  # Default to lat/lon WGS84
            
        if self.timeepoch is not None:
            self.group._v_attrs.timeepoch = self.timeepoch.__str__()
        else:
            self.group._v_attrs.timeepoch = "2000-01-01 00:00:00"
        self.group._v_attrs.timeunit = self.timeunit or 's'
    
    def get_timestamp(self, datetime=None):
        """Convert the passed datetimes to timestamps according to the specified
        timeepoch and timeunit of the dataset. The timestamp is an integer value
        using the timeunit (us, ms, s, hours, minutes, days) as base unit and 
        maximum precision (using s as time unit will resolve only seconds, any 
        fractions will be cut away).
        
        Parameters
        ----------
        datetime : string  or  (iterable of) datetime.datetime object(s)
            If a string is passed, it must be parsable by the dateutil.parser
            parse function. The string format "2000-01-01 01:01:01+01:00" is
            preferred. Both string and datetime objects must be time zone aware
            if the timeepoch specified for the dataset is timezone aware.
            If an iterable is passed, the elements must be datetime.datetime
            objects.
                
        Returns
        -------
        timestamp :  (list of) long(s)
            Integer representing the number of time units (us, ms, s, h, m, d 
            as specified for the dataset) since the timeepoch.
            If an iterable was passed to the method, a list of timestamps will
            be returned.
            
        Notes
        -----
        If the timeepoch is timezone-offset aware, the datetime argument must
        also be timezone-offset aware.
        
        Using timezone-offsets (like '-03:00' instead of 'Europe/Copenhagen')
        ensures that no daylight savings time information is included.
        
        It is recommended to use UTC time (by definition has no dst) for the 
        timeepoch of the dataset by appending '+00:00' to the epoch in the 
        definition.        
        """
        def _get_timestamp(datetime):
            # convert dt.datetime object to timestamp
            ts = (datetime-self.timeepoch).total_seconds()
            return int(ts*self._timeunit_multiplier[self.timeunit])
        
        iterable = True
        
        if isinstance(datetime, str):
            # parse string to datetime object
            #datetime = [dateutil.parser.parse(datetime)]
            datetime = np.array([np.datetime64(datetime)])
            iterable=False
        
        elif not hasattr(datetime, '__iter__'):
            if not isinstance(datetime, np.datetime64):
                datetime = np.datetime64(datetime)
            datetime = np.array([datetime])
            iterable = False

        #mytime = np.datetime64(self.timeepoch) + np.array(timestamp).astype('timedelta64[{0}]'.format(self.timeunit))
            
        timestamp = (datetime-self.timeepoch).astype('timedelta64[{0}]'.format(self.timeunit))
        
        #timestamp = []
        #for ix in range(len(datetime)):
        #    datetime[ix] = _get_timestamp(datetime[ix])
            
        if iterable:    
            return timestamp.astype(int)
        else:
            return timestamp.astype(int)[0]
            
    def get_time(self, timestamp=None):
        """Convert the passed timestamps to datetimes according to the specified
        timeepoch and timeunit of the dataset. The timestamp is an integer value
        using the timeunit (us, ms, s, hours, minutes, days) as base unit and 
        maximum precision (using s as time unit will resolve only seconds, any 
        fractions will be cut away).
        
        Parameters
        ----------
        timestamp : int  or  long  (or similar)
            An integer representing the number of timeunits from the timeepoch. 
            
        Returns
        -------
        datetime : datetime.datetime object
            The datetime object resulting from adding the number of timeunits
            specified by timestamp to the datetime represented by the timeepoch
            of the dataset.
            
        Notes
        -----
        If the timeepoch is timezone-offset aware, resulting datetime will also 
        be timezone-offset aware.
        """
        
        def _get_time(timestamp):
            """convert timestamp to dt.datetime object"""
            if self.timeunit == 'd':
                t = dt.timedelta(days=timestamp)
            elif self.timeunit == 'h':
                t = dt.timedelta(hours=timestamp)
            elif self.timeunit == 'm':
                t = dt.timedelta(minutes=timestamp)
            elif self.timeunit == 's':
                t = dt.timedelta(seconds=timestamp)
            elif self.timeunit == 'ms':
                t = dt.timedelta(milliseconds=timestamp)
            elif self.timeunit == 'us':
                t = dt.timedelta(microseconds=timestamp)
                
            return t+self.timeepoch
        
        iterable = True
        
        if isinstance(timestamp, str):
            # parse string to datetime object
            timestamp = np.array([timestamp])
            iterable=False
        
        elif not hasattr(timestamp, '__iter__'):
            timestamp = np.array([timestamp])
            iterable = False
        
        # convert timestamp to seconds and add epoch
        mytime = np.datetime64(self.timeepoch) + np.array(timestamp).astype('timedelta64[{0}]'.format(self.timeunit))
        #timestamp = timestamp.astype(dt.datetime) # only possible by iteration: timestamp[0].replace(tzinfo=dt.timezone.utc).astimezone(self.timeepoch.tzinfo)
        
        # Old slow code using iteration
        #for ix in range(len(timestamp)):
        #    timestamp[ix] = _get_time(int(timestamp[ix]))
            
        if iterable:    
            return mytime
        else:
            return mytime[0]
    
    def get_datatypeid(self, **kwargs):
        """Make a lookup for a DataTypeID in the DataType table located at the
        root of the hdf5 file.
        
        Parameters
        ----------
        kwargs : key=value pairs
            Each key is one of ['Name', 'Unit', 'Symbol', 'Explanation']. The
            method will look up the DataTypeID corresponding to the combination
            of keys and values. E.g. Name='R' will look up the DataTypeID of 
            a resistance measurement.
        
        Returns
        -------
        DataTypeID : int
            The DataTypeID of the row returned by the lookup operation.
        """
        return datastore._get_datatypeid(self.h5file, **kwargs)

