#!/usr/bin/env python

#import numpy as np
from numpy import array, arange, mod
import serial
import struct
import time
import re
import pdb

TimeOutLimitSecsES1064=5  # max time (in seconds) to wait for response from ES1064
TimeOutLimitSecsSASx000=20  # max time (in seconds) to wait for response from SAS1000/SAS4000

# Frame types
FT_Request = 0
FT_Response = 1
FT_Notification = 2
FT_NACK = 3   # What is this ???

FT_dict = {
        FT_Request: 'FT_Request',
        FT_Response: 'FT_Response',
        FT_Notification: 'FT_Notification',
        FT_NACK: 'FT_NACK'}


# Available operations
PD_Class_ElectrodeSelector = 5 * 1024;                          # 5120
PD_OP_ES_Select = PD_Class_ElectrodeSelector + 101;             # 5221
PD_OP_ES_DisconnectAll = PD_Class_ElectrodeSelector + 102;      # 5222
PD_OP_ES_Cmd = PD_Class_ElectrodeSelector + 103;                # 5223
PD_OP_ES_ContactTest = PD_Class_ElectrodeSelector + 104;        # 5224
PD_OP_ES_Selftest = PD_Class_ElectrodeSelector + 105;           # 5225
PD_OP_ES_Alarm = PD_Class_ElectrodeSelector + 106;              # 5226
PD_OP_ES_Connect_P1C1_P2C2 = PD_Class_ElectrodeSelector + 107;  # 5227
PD_NF_ES_ErrorCode = PD_Class_ElectrodeSelector + 108;          # 5228
PD_OP_ES_ConnectAllToC2 = PD_Class_ElectrodeSelector + 109;     # 5229
PD_OP_ES_ConnectOneToC1 = PD_Class_ElectrodeSelector + 110;     # 5230
PD_OP_ES_CountES1064 = 1124

OP_dict = {
        PD_Class_ElectrodeSelector: 'PD_Class_ElectrodeSelector',
        PD_OP_ES_Select: 'PD_OP_ES_Select',
        PD_OP_ES_DisconnectAll: 'PD_OP_ES_DisconnectAll',
        PD_OP_ES_Cmd: 'PD_OP_ES_Cmd',
        PD_OP_ES_ContactTest: 'PD_OP_ES_ContactTest',
        PD_OP_ES_Selftest: 'PD_OP_ES_Selftest',
        PD_OP_ES_Alarm: 'PD_OP_ES_Alarm',
        PD_OP_ES_Connect_P1C1_P2C2: 'PD_OP_ES_Connect_P1C1_P2C2',
        PD_NF_ES_ErrorCode: 'PD_NF_ES_ErrorCode',
        PD_OP_ES_ConnectAllToC2: 'PD_OP_ES_ConnectAllToC2',
        PD_OP_ES_ConnectOneToC1: 'PD_OP_ES_ConnectOneToC1',
        PD_OP_ES_CountES1064: 'PD_OP_ES_CountES1064'}


SequenceNo = array([0], dtype='uint16')   # What is this???

HEX_digits = array([48,49,50,51,52,53,54,55,56,57,65,66,67,68,69,70], dtype='uint8')

def asc2hex(val):
    """Convert an ascii code (uint8) to two digit hex code string"""
    return chr(HEX_digits[val/16]) + chr(HEX_digits[mod(val,16)])

def hex2asc(s):
    """Convert to two digit hex code string to an ascii code (uint8)"""
    return int(s, 16)


class EScomm(object):
    def __init__(self, cmdstr=None, hdr=None, args=None, fromBigEndian=True):
        if cmdstr is not None:
            self.hdr = PT_RequestHeader(*RequestHeader_from_cmdstring(cmdstr, fromBigEndian))
            self.args = RequestArgs_from_cmdstring(cmdstr, fromBigEndian)
        else:
            raise NotImplementedError('EScomm from hdr and args not implemented')

    def __str__(self):
        s = self.hdr.__str__()
        s += "Arguments:         {0}\n".format(self.args)
        return s

def RequestHeader_from_cmdstring(cmdstr, fromBigEndian=True):
    # Take the first 12 characters corresponding to the Request Header
    cs = cmdstr[0:12]
    # Split in groups of two, and convert to ascii code then to char
    al = [chr(hex2asc(cs[i:i+2])) for i in range(0, len(cs), 2)]
    if fromBigEndian:
        RqHdr = struct.unpack('>BBHH', ''.join(al))
    else:
        RqHdr = struct.unpack('<BBHH', ''.join(al))
    return RqHdr

def RequestArgs_from_cmdstring(cmdstr, fromBigEndian=True):
    # Take the characters after the header, and without the checksum
    cs = cmdstr[12:-2]
    # Split in groups of two, and convert to ascii code then to char
    al = [chr(hex2asc(cs[i:i+2])) for i in range(0, len(cs), 2)]
    n = len(al)/2
    if fromBigEndian:
        RqArgs = struct.unpack('>'+'H'*n, ''.join(al))
    else:
        RqArgs = struct.unpack('>'+'H'*n, ''.join(al))
    return RqArgs

def decode_cmdstring(cmdstr, fromBigEndian=True):
    hdr = PT_RequestHeader(*RequestHeader_from_cmdstring(cmdstr, fromBigEndian))
    args = RequestArgs_from_cmdstring(cmdstr, fromBigEndian)
    d = {'hdr': hdr, 'args':args}
    return d

class PT_BaseClass(object):
    def __init__(self, alist, bytesize):
        self.list = alist
        self.bytesize = bytesize

    def toByteArray(self, toBigEndian=True):
        if toBigEndian:
            ba = struct.pack('>'+self.bytesize, *self.list)
        else:
            ba = struct.pack('<'+self.bytesize, *self.list)
        return [ord(b) for b in ba]


class PT_RequestHeader(PT_BaseClass):
    def __init__(self, ControllerAddress, FrameType, OperationID, SequenceNo):
        """Make a list of header entries with correct dtype

        """
        ControllerAddress = array([ControllerAddress], dtype='uint8')
        FrameType = array([FrameType], dtype='uint8')
        OperationID = array([OperationID], dtype='uint16')
        SequenceNo = array([SequenceNo], dtype='uint16')
        self.list = [ControllerAddress,
                       FrameType,
                       OperationID,
                       SequenceNo]
        self.bytesize = 'BBHH'

    def __str__(self):
        s = ["ControllerAddress: {0}\n".format(int(self.list[0])),
               "FrameType:         {0}\n".format(FT_dict[int(self.list[1])]),
               "Operation:         {0}\n".format(OP_dict[int(self.list[2])]),
               "SequenceNo:        {0}\n".format(int(self.list[3]))]
        return ''.join(s)


class PT_ES_Select(PT_BaseClass):
    def __init__(self, C1, C2, P1, P2):
        """ Create electrode select array.
        C1, C2:  integers
        P1, P2:  4 integer arrays or lists

        """
        self.list = [C1, C2]
        for n in [0,1,2,3]:
            self.list.append(P1[n])
            self.list.append(P2[n])
        self.bytesize = 'H'*10


class PT_ES_OneElectrode(PT_BaseClass):
    def __init__(self, adr):
        self.list = [adr]
        self.bytesize = 'H'

class PT_ES_TwoElectrodes(PT_BaseClass):
    def __init__(self, C1, C2):
        self.list = [C1, C2]
        self.bytesize = 'HH'


class ESadr(object):
    def __init__(self, fname=None):
        if fname:
            self.readADR(fname)
        else:
            self.eid = arange(1,65)
            self.adr = arange(1,65)
            self.takeout = ['1-{0}'.format(n) for n in arange(1,33)]
            self.takeout.extend(['2-{0}'.format(n) for n in arange(1,33)])

	def eid2adr(self, eid):
		return self.adr[self.eid.index(eid)]

    def adr2eid(self, adr):
        return self.eid[self.adr.index(adr)]

	def eid2tko(self, eid):
		return self.takeout[self.eid.index(eid)]

    def adr2tko(self, adr):
        return self.takeout[self.adr.index(adr)]

    def readADR(self, fname):
        with open(fname,'r') as f:
            s = f.readline()
            s = s.split()
            self.nCables = int(s[0])
            self.takeoutsPerCable = int(s[1])
            s = f.readline()
            s = s.split()
            self.esepMultiplication = float(s[0])
            self.esepMultiplication = float(s[0])
            s = f.readline()
            s = s.split()
            self.nTakeouts = float(s[0])
            self.eid = []
            self.adr = []
            self.takeout = []
            for n in arange(self.nTakeouts):
                s = f.readline()
                s = s.split()
                self.eid.append(int(s[0]))
                self.adr.append(int(s[1]))
                self.takeout.append(s[2])


class ES1064(object):
    """
    Reverse engineering from ERIC software:

    ERIC S0: Alarm:        0100146A0001000A76  (Eric always gives 01 even if it is switch number 8!)
    ERIC S1: Alarm:        0100146A0001000A76
    MyES S1: Alarm:        0100146A0001000A76

    ERIC S0: No of ES1064: 0000046400020096
    ERIC S1: No of ES1064: 0000046400110087
    MyES S0: No of ES1064: 0000046400010097

    ERIC S0: Reset all:    000014660001000A7B  (Eric always gives 00 even if it is switch number 8!)
    ERIC S1: Reset all:    000014660001000A7B
    MyES S1: Reset all:    010014660001000A7A

    ERIC S0: Set All C2:   0000146D0001000A6D
    ERIC S1: Set All C2:   0100146D0001000A73
    ERIC S8: Set All C2:   0800146D0001000A6C
    MyES S1: Set All C2:   0100146D0001000A73


    With Switch #1:
    Alarm:        0100146A0009000A6E
    No of ES1064: 0000046400110087
    Reset all:    00001466000D000A6F
    Set All C2:   0100146D0010000A64

    """


    def __init__(self, port, baudrate=9600, bytesize=serial.EIGHTBITS,
                 stopbits=serial.STOPBITS_ONE, parity=serial.PARITY_NONE,
                 dsrdtr=True, rtscts=False, xonxoff=False,
                 timeout=TimeOutLimitSecsES1064,
                 ControllerAddress=1, debug=False):
        self.ControllerAddress = ControllerAddress
        self.debug = debug
        self.SequenceNo = -1
        try:
            self.serial = serial.serial_for_url(port, baudrate,
                    bytesize=bytesize, stopbits=stopbits, parity=parity,
                    dsrdtr=dsrdtr, rtscts=rtscts, xonxoff=xonxoff,
                    timeout=timeout)
        except AttributeError:
            # happens when the installed pyserial is older than 2.5. use the
            # Serial class directly then.
            self.serial = serial.Serial(port, baudrate,
                    bytesize=bytesize, stopbits=stopbits, parity=parity,
                    dsrdtr=dsrdtr, rtscts=rtscts, xonxoff=xonxoff,
                    timeout=timeout)

    def close(self):
        try:
            self.serial.close()
        except:
            pass

    def initialize(self):
        resp = dict()
        cmd = dict()

        resp['countES1064'],cmd['countES1064'] = self.countES1064()
        time.sleep(0.1)

        resp['resetAll'],cmd['resetAll'] = self.resetAll()
        time.sleep(0.1)

        # Do some response checking to establish if everything is fine...
        # Not implemented yet.


    def sendMessages(self, AFrameType, AOperationID, CmdArgList=[],
                     AControllerAddress=None):
        # This is the id of the message sent
        self.SequenceNo += 1

        if AControllerAddress is not None:
            AControllerAddress = self.ControllerAddress

        # Create the request
        Request = PT_RequestHeader(self.ControllerAddress, AFrameType,
                                   AOperationID, self.SequenceNo)
        #print Request

        # generate array of integers to send
        SendArr = Request.toByteArray(toBigEndian=True)  # Convert request to byte array
        #print SendArr
        #NewArray = SendArr[::-1]   # Reverse the byte array
        NewArray = SendArr   # Make copy (not needed in python...)
        NewArray.extend(list(CmdArgList))  # append any arguments
        #print NewArray

        # calculate and append checksum

        chksum = 256-sum(NewArray)
        NewArray.append(chksum)
        #print NewArray

        cmd = ''
        # Now write the command
        self.serial.write(chr(2))  # initiation command?
        for n in NewArray:
            s = asc2hex(n)
            self.serial.write(s)
            cmd += s
        self.serial.write(chr(3))  # initiation command?
        cmd = chr(2)+cmd+chr(3)

        if self.debug:
            print("Command:  {0}".format(cmd))
        # read the response
        reply = self.getResponse()
        if self.debug:
            print("Response: {0}".format(reply))
        return reply, cmd

    def getResponse(self, timeout=TimeOutLimitSecsES1064):
        d = self.serial.getSettingsDict()
        d['timeout'] = timeout
        self.serial.applySettingsDict(d)

        resp = self.serial.read(1)  # this will block execution until reply or timeout
#        if not resp:
#            raise IOError('No response received')

        timeout = time.time() + 0.5
        while True:
            if self.serial.inWaiting() > 0:
                resp += self.serial.read(self.serial.inWaiting())
                timeout = time.time() + 0.5
            if time.time() > timeout:
                break
        return resp

    def setRelays(self, C1,C2,P1,P2):
        """Set the relays of ES1064 to the specified adresses.

        C1,C2:    Integers
        P1,P2:    Arrays of integers (max size 4)

        """

        ES_Select = PT_ES_Select(C1, C2, P1, P2)
        CmdArgList = ES_Select.toByteArray()

        reply = self.sendMessages(FT_Request,
                                  PD_OP_ES_Select,
                                  CmdArgList)
        return reply

    def setAllC2(self):
        # Connect all electrodes to C2
        reply = self.sendMessages(FT_Request, PD_OP_ES_ConnectAllToC2, [0,10])
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def soundAlarm(self):
        # Connect all electrodes to C2
        reply = self.sendMessages(FT_Request, PD_OP_ES_Alarm, [0,10])
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def resetAll(self):
        # Connect all electrodes to C2
        reply = self.sendMessages(FT_Request, PD_OP_ES_DisconnectAll, [0,10])
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def countES1064(self):
        # Count number of ES1064 available in network
        reply = self.sendMessages(FT_Request, PD_OP_ES_CountES1064,
                                  AControllerAddress=0,
                                  CmdArgList=[0])
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def connectP1C1andP2C2(self):
        reply = self.sendMessages(FT_Request, PD_OP_ES_Connect_P1C1_P2C2, [0, 0])
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def connectOneToC1(self, adr):
        ES_OneElectrode = PT_ES_TwoElectrodes(adr, 0)
    #        ES_OneElectrode = PT_ES_OneElectrode(adr)
#        ES_OneElectrode = PT_ES_Select(adr, 0, [0,0,0,0],[0,0,0,0])
        CmdArgList = ES_OneElectrode.toByteArray()
        reply = self.sendMessages(FT_Request, PD_OP_ES_ConnectOneToC1, CmdArgList)
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def contactTest(self, adr):
        #pdb.set_trace()
        ES_OneElectrode = PT_ES_OneElectrode(adr)
        CmdArgList = ES_OneElectrode.toByteArray()
        reply = self.sendMessages(FT_Request, PD_OP_ES_ContactTest, CmdArgList)
#        if not reply:
#            raise IOError('No response from ES1064!')
        return reply

    def setFocusOne(self, adr):
        reply = ''
        cmd = ''

        # Connect one electrode to C1 all others to C2
        # At same time set P1 to C1 and P2 to C2
        t = self.contactTest(adr)
        reply += t[0]
        cmd += t[1]

        # According to Per Hedblom, there is an error in the ES1064
        # so that the ConnectOneToC1 does not work.
        # Thus the procedure below will not work.

        ## Connect all electrodes to C2
        #t = self.setAllC2()
        #reply += t[0]
        #cmd += t[0]
        #
        ## Connect one electrode to C1
        #t = self.connectOneToC1(adr)
        #reply += t[0]
        #cmd += t[0]
        #
        ## Connect P1 to C1 and P2 to C2
        #t = self.connectP1C1andP2C2()
        #reply += t[0]
        #cmd += t[0]

        return reply, cmd


class SASx000(object):
    def __init__(self, port, baudrate=115200, bytesize=serial.EIGHTBITS,
                 stopbits=serial.STOPBITS_ONE, parity=serial.PARITY_NONE,
                 dsrdtr=True, rtscts=False, xonxoff=False,
                 timeout=TimeOutLimitSecsSASx000,
                 nChannels=1, debug=False):
        self.nChannels = nChannels
        self.debug = debug
        try:
            self.serial = serial.serial_for_url(port, baudrate,
                    bytesize=bytesize, stopbits=stopbits, parity=parity,
                    dsrdtr=dsrdtr, rtscts=rtscts, xonxoff=xonxoff,
                    timeout=timeout)
        except AttributeError:
            # happens when the installed pyserial is older than 2.5. use the
            # Serial class directly then.
            self.serial = serial.Serial(port, baudrate,
                    bytesize=bytesize, stopbits=stopbits, parity=parity,
                    dsrdtr=dsrdtr, rtscts=rtscts, xonxoff=xonxoff,
                    timeout=timeout)

    def close(self):
        try:
            self.serial.close()
        except:
            pass

    def initialize(self):
        resp = dict()
        cmd = dict()

        resp['Version'],cmd['Version'] = self.getVersion()
        time.sleep(0.1)

        resp['Serial'],cmd['Serial'] = self.getSerial()
        time.sleep(0.1)

        # Do some response checking to establish if everything is fine...
        # Not implemented yet.

        return resp

    def SendMessages(self, command, CmdArgList=[], getResponse=True):
        CmdString = command
        if CmdArgList:
            CmdString += ' '
            for id,arg in enumerate(CmdArgList):
                if arg == int(arg):
                    CmdArgList[id] = '{0:d}'.format(int(arg))
                else:
                    CmdArgList[id] = '{0:.6f}'.format(arg)

            CmdString += ','.join(CmdArgList)

        CmdString += '!'
        # First flush any unread input
        self.serial.flushInput()

        # Now write the command
        self.serial.write(CmdString)

        if self.debug:
            print("Command:  " + CmdString)

        # read the response, which is a '#' to signify that the SAS starts executing
        reply = self.serial.read(1)  # this will block execution until reply or timeout
        if not reply:
            raise IOError('No response from SAS')
        if reply != '#':
            raise IOError('Unrecognized response from SAS: "{0}"'.format(reply))

        if getResponse:
            reply += self.getResponse()

        if self.debug:
            print("Response: " + reply)

        return reply, CmdString


    def getResponse(self, timeout=TimeOutLimitSecsSASx000):
        d = self.serial.getSettingsDict()
        d['timeout'] = timeout
        self.serial.applySettingsDict(d)

        resp = self.serial.read(1)  # this will block execution until reply or timeout
#        if not resp:
#            raise IOError('No response received')

        timeout = time.time() + 1
        while True:
            if self.serial.inWaiting() > 0:
                resp += self.serial.read(self.serial.inWaiting())
                timeout = time.time() + 1
            if time.time() > timeout:
                break
        return resp


    def getSerial(self):
        cmd = 'GID'
        resp,cmd = self.SendMessages(cmd)
        return resp, cmd

    def getVersion(self):
        cmd = 'VER'
        resp,cmd = self.SendMessages(cmd)
        return resp, cmd

    def setDefault(self):
        cmd = 'DFL'
        resp,cmd = self.SendMessages(cmd)
        return resp, cmd

    def setErrorChecking(self, err4=0, err5=0, algorithm=1, speed=2):
        """
        err4:           Check for drastic increase in total resistance between
                                C1 and C2    0 = NO,  1 = YES
        err5:           Check for drastic decrease in total resistance between
                                C1 and C2    0 = NO,  1 = YES
        algorithm:      Select algorithm for setting up current output
                            0 = safe mode,  1 = smart mode
        speed:          Select speed for setting up current output
                            0 = slow,  1 = medium, 2 = fast
        """
        cmd = 'SEC'
        CmdArgList = [err4, err5, algorithm, speed]
        resp,cmd = self.SendMessages(cmd, CmdArgList)
        return resp, cmd

    def setIP(self):
        cmd = 'STI'
        raise NotImplementedError()
        resp,cmd = self.SendMessages(cmd)
        return resp, cmd

    def setMode(self, mode):
        cmd = 'OPM'
        resp,cmd = self.SendMessages(cmd, [mode])
        return resp, cmd

    def setResistivity(self, I, Imode, frq, td, tacq):
        cmd = 'STR'
        CmdArgList = [I, Imode, frq, td, tacq]
        resp,cmd = self.SendMessages(cmd, CmdArgList)
        return resp, cmd

    def setSP(self):
        cmd = 'STS'
        raise NotImplementedError()
        resp,cmd = self.SendMessages(cmd, CmdArgList)
        return resp, cmd

    def setStack(self, Nmin=2, Nmax=2, Elim=1.0, Norm=1):
        if Nmax < Nmin:
            raise ValueError('Nmax must be larger than or equal to Nmin')
        if mod(Elim,0.5) != 0:
            raise ValueError('Elim must be specified in steps of 0.5')

        cmd = 'SAS'
        resp,cmd = self.SendMessages(cmd, [Nmin, Nmax, Elim, Norm])
        return resp, cmd

    def makeSound(self, freq):
        freq = array(list(freq))
        if any(freq<100) or any(freq>20000):
            raise ValueError('Accepted values are 100<freq<20000')
        cmd = 'SND'
        resp,cmd = self.SendMessages(cmd, list(freq))
        return resp, cmd

    def contactTest(self):
        cmd = 'TST'
        resp,cmd = self.SendMessages(cmd)
        return resp, cmd

    def trigger(self):
        cmd = 'TRG'
        resp,cmd = self.SendMessages(cmd)
        resp += self.getResponse()
        return resp, cmd


def testES1064comm(comPort='COM4'):
    my1064 = ES1064(comPort)
    resp = dict()
    cmd = dict()

    try:
        resp['countES1064'],cmd['countES1064'] = my1064.countES1064()
        time.sleep(2)

        resp['soundAlarm'], cmd['soundAlarm'] = my1064.soundAlarm()
        time.sleep(2)

        resp['resetAll'],cmd['resetAll'] = my1064.resetAll()
        time.sleep(2)

        resp['setAllC2'],cmd['setAllC2'] = my1064.setAllC2()
        time.sleep(2)

        resp['connectP1C1andP2C2'], cmd['connectP1C1andP2C2'] = my1064.connectP1C1andP2C2()
        time.sleep(2)

        resp['connectOneToC1'], cmd['connectOneToC1'] = my1064.connectOneToC1(10)
        time.sleep(2)

        resp['setFocusOne'], cmd['setFocusOne'] = my1064.setFocusOne(10)
        time.sleep(2)

        resp['resetAll2'], cmd['resetAll2'] = my1064.resetAll()

    finally:
        my1064.close()

    print(' ')
    for k in list(resp.keys()):
        print('Command:  {0}:  {1}'.format(k,cmd[k]))
        print('Response: {0}:  {1}'.format(k,resp[k]))
        print(' ')

    return resp, cmd


def initComm(comSAS='COM3', comES1064='COM4',
                  SASkwargs=dict(), ES1064kwargs=dict()):

    myES1064 = ES1064(comES1064)
    mySAS1000 = SASx000(comSAS)
    resp = dict()
    cmd = dict()

    resp['countES1064'],cmd['countES1064'] = myES1064.countES1064()
    time.sleep(2)

    resp['resetAll'],cmd['resetAll'] = myES1064.resetAll()
    time.sleep(2)

    resp['SAS_Version'],cmd['SAS_Version'] = mySAS1000.getVersion()
    time.sleep(2)

    resp['SAS_Serial'],cmd['SAS_Serial'] = mySAS1000.getSerial()
    time.sleep(2)

    print(' ')
    for k in list(resp.keys()):
        print('Command:  {0}:  {1}'.format(k,cmd[k]))
        print('Response: {0}:  {1}'.format(k,resp[k]))
        print(' ')
    #for k,v in resp.items():
    #    print '{0}:  {1}'.format(k,v)

    return mySAS1000, myES1064

def setResistivityMeasurement(mySAS1000, myES1064, I=1):
    resp = dict()
    cmd = dict()

    resp['resetAll'],cmd['resetAll'] = myES1064.resetAll()
    time.sleep(2)

    resp['SAS_setResistivity'],cmd['SAS_setResistivity'] = \
                mySAS1000.setResistivity(I, 0, 50, 0.2, 0.3)
    time.sleep(2)

    resp['SAS_setStack'],cmd['SAS_setStack'] = \
                mySAS1000.setStack(2, 2, 1.0, 1)
    time.sleep(2)

    resp['SAS_setMode'],cmd['SAS_setMode'] = \
                mySAS1000.setMode(2)
    time.sleep(2)

    print(' ')
    for k in list(resp.keys()):
        print('Command:  {0}:  {1}'.format(k,cmd[k]))
        print('Response: {0}:  {1}'.format(k,resp[k]))
        print(' ')
    #for k,v in resp.items():
    #    print '{0}:  {1}'.format(k,v)

    return resp, cmd

def doMeasurement(C1, C2, P1, P2, mySAS1000, myES1064):
    """Trigger a measurement on the specified electrodes. The measurement
    parameters must be previously set by calls to the appropriate methods of
    the mySAS1000 object.

    The function will:
    1)  Set relays of ES1064
    2)  Make a contact test
    3)  Trigger SAS measurement
    4)  Print the commands and responses to terminal and return them to caller.

    """
    resp = dict()
    cmd = dict()

    resp['setRelays'],cmd['setRelays'] = myES1064.setRelays(C1, C2, P1, P2)
    time.sleep(2)

    resp['SAS_contact'],cmd['SAS_contact'] = mySAS1000.contactTest()
    time.sleep(2)

    resp['SAS_trigger'],cmd['SAS_trigger'] = mySAS1000.trigger()
    resp['SAS_trigger'] += mySAS1000.getResponse()
    time.sleep(2)

    print(' ')
    for k in list(resp.keys()):
        print('Command:  {0}:  {1}'.format(k,cmd[k]))
        print('Response: {0}:  {1}'.format(k,resp[k]))
        print(' ')

    return resp, cmd


def testMeasurement(comSAS='COM3', comES1064='COM4'):
    """Simple test of measurements with SAS1000 and ES10-64

    Will do a single 4-electrodfe resistivity measurment on electrode
    adresses C1=33, P1=34, P2=35, C2=36.

    """
    mySAS1000, myES1064 = initComm(comSAS, comES1064)
    setResistivityMeasurement(mySAS1000, myES1064, I=1)
    doMeasurement(33, 36, [34,0,0,0], [35,0,0,0], mySAS1000, myES1064)
    return mySAS1000, myES1064


def parse_trigger_response(resp):
    """Parse the response from the SASx000 unit after triggering a measurement.

    Example response:
    !CH1 2,237.449423,0.063567,2

    Parse result is a dictionary:
    Channel: 1            [-]
    I: 0.002        [A]
    V: 237.449423   [V]
    err:   0.063567     [%]
    stacks:  2            [-]

    """

    response = dict()
    l = re.split('[,\s]+',resp)
    if l[0][1:3] == "CH":
        response['Channel'] = int(l[0][3])
    else:
        raise ValueError('Unrecognized instrument response. Unable to parse: {0}'.format(resp))

    response['I'] = float(l[1])/1000
    response['V'] = float(l[2])
    response['err'] = float(l[3])
    response['stacks'] = int(l[4])

    return response




