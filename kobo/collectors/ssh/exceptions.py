class SSHCollectorError(Exception):
    pass


class DownloadError(SSHCollectorError):
    pass


class SuspiciousFileSizeError(SSHCollectorError):
    pass
