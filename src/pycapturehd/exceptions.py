class CaptureHDError(Exception): pass
class ConnectionLost(CaptureHDError): pass
class NotReady(CaptureHDError): pass
class InvalidState(CaptureHDError): pass
class CommandUncertain(CaptureHDError): pass
