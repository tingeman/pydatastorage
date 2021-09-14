import re
import os
import sys
from collections import OrderedDict as odict
from collections import defaultdict
from lxml import etree
import pdb

ENVIRONMENT_VARIABLE = "PYDATASTORAGE_SETTINGS_FILE"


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
    

def etree_to_dict(t):
    # From http://stackoverflow.com/questions/7684333/converting-xml-to-dictionary-using-elementtree
    d = {t.tag: {} if t.attrib else None}
    children = list(t)
    if children:
        dd = defaultdict(list)
        for dc in map(etree_to_dict, children):
            for k, v in dc.iteritems():
                if k == etree.Comment:
                    dd['!FileComment!'].append(v)
                else:
                    dd[k].append(v)
        d = {t.tag: {k:v[0] if len(v) == 1 else v for k, v in dd.iteritems()}}
    if t.attrib:
        d[t.tag].update(('@' + k, v) for k, v in t.attrib.iteritems())
    if t.text:
        text = t.text.strip()
        if children or t.attrib:
            if text:
              d[t.tag]['#text'] = text
        else:
            d[t.tag] = text
    return d

def etree_to_attrdict(t):
    return AttrDict(etree_to_dict(t))
    
def etree_to_config(t):
    return Config(etree_to_dict(t))

def dict_to_etree(d):
    # From http://stackoverflow.com/questions/7684333/converting-xml-to-dictionary-using-elementtree
    def _to_etree(d, root):
        if not d:
            pass
        elif isinstance(d, (str, unicode)):
            root.text = d
        elif isinstance(d, dict):
            for k,v in d.items():
                assert isinstance(k, (str, unicode))
                if k.startswith('#'):
                    assert k == '#text' and isinstance(v, (str, unicode))
                    root.text = v
                elif k.startswith('@'):
                    assert isinstance(v, (str, unicode))
                    root.set(k[1:], v)
                elif k == '!FileComment!':
                    # This is from inside a <!--    --> tag, and it will not
                    # end up in the same location, so drop it!
                    pass
                elif isinstance(v, list):
                    for e in v:
                        _to_etree(e, etree.SubElement(root, k))
                else:
                    _to_etree(v, etree.SubElement(root, k))
        else: assert d == 'invalid type'
    assert isinstance(d, dict) and len(d) == 1
    tag, body = next(iter(d.items()))
    node = etree.Element(tag)
    _to_etree(body, node)
    return node
            
def expand_variable(string, variable_dict):
    """Expand path variables enclosed in %variable% based on keys and values
    in the variable_dict dictionary argument.
    
    """
    def repl(matchobj):
        try:
            return variable_dict.get_any(matchobj.group(1))
        except AttributeError:
            # variable dict is not a subclass of AttrDict
            # assume it is a normal dict-type container
            try:
                return variable_dict[matchobj.group(1)]
            except KeyError:
                return matchobj.group(0)
        except KeyError:
            return matchobj.group(0)
    
    result = re.sub('%(.*)%', repl, string)
    while result != string:
        string = result
        result = re.sub('%(.*)%', repl, string)
    
    return result

    
def expand_path(path, path_dict):
    p = expand_variable(path, path_dict)
    return os.path.normpath(p)


class AttrDict(dict):
    """A dict class where keys kcan also be accessed as attributes.
    Inspired by the IPython config system.
    
    Two Config instances can be merged as well.
    """
    
    def __init__(self, *args, **kwds):
        super(AttrDict, self).__init__(*args, **kwds)
        super(AttrDict, self).__setattr__('__dict__', self)
        #if args and isinstance(args[0], dict):
        #    for k, v in args[0].items():
        #        self.__setitem__(k,v)
        #for k, v in kwds.items():
        #        self.__setitem__(k,v)
        self._ensure_subtype()
        
    def _ensure_subtype(self):
        """ensure that sub-dicts that should be also AttrDict objects (or any
        sub-class) actually are.
        """
        for key in self:
            obj = self[key]
            if isinstance(obj, dict) \
                    and not isinstance(obj, self.__class__):
                self[key] = self.__class__(obj)

    def get_any(self, key):
        if key in self:
            return self[key]
        else:
            for k, v in self.items():
                if isinstance(v, AttrDict):
                    # this is an AttrDict, so recurse through sub-dirs
                    try:
                        return v.get_any(key)
                    except:
                        pass
                elif isinstance(v, dict):
                    # this is a standard dict object,
                    # so no recursion of sub-keys
                    try:
                        return v[key]
                    except:
                        pass
                        
        raise KeyError(key)                 

        
class Config(AttrDict):
    def __init__(self, *args, **kwargs):
        super(Config, self).__init__(*args, **kwargs)
        self._expand_envvars()
        
    def _expand_envvars(self, env_dict=None):
        envvars = AttrDict()
        # if an env_dict is passed, search that for replacement strings
        # otherwise search self.
        if env_dict:
            envvars.update(env_dict)
        else:
            envvars.update(self)
        
        # also include SETTINGS Config in search
        try:
            envvars.update(SETTINGS)
        except:
            pass
            
        for k, v in self.items():
            if isinstance(v, AttrDict):
                v._expand_envvars(envvars)
                self[k] = v
            else:
                try:
                    v = expand_variable(v, envvars)
                except:
                    pass
                self[k] = v

   
def get_settings(settings_file):
    # Read and parse configuration xml
    if not settings_file:
        return AttrDict()
        
    settings_xml = etree.parse(settings_file)
    settings = Config(etree_to_attrdict(settings_xml.getroot())['settings'])
    settings._expand_envvars(settings.paths)
    
    return settings
    
                
def load_settings():
    # Get the user settings file name and path
    try:
        user_settings_file = os.environ[ENVIRONMENT_VARIABLE]
        if not user_settings_file: # If it's set but is an empty string.
            raise KeyError
    except KeyError:
        #raise KeyError('Settings cannot be imported, because environment '
        #               'variable {0} is undefined.'.format(ENVIRONMENT_VARIABLE))
        user_settings_file = None
        
    # read and parse global settings
    global_settings_path = os.path.abspath(module_path())
    settings = get_settings(os.path.join(global_settings_path,
                                         'global_settings.xml'))
    
    # read and parse local settings
    user_settings = get_settings(user_settings_file)
    
    # combine
    settings.update(user_settings)
    
    return settings

    
SETTINGS = load_settings()
    
    