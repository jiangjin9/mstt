from abc import ABC, abstractmethod

class BaseMonitor(ABC):
    """
    Abstract base class for all monitors.
    """

    def __init__(self, config):
        self.config = config

    @abstractmethod
    def start(self):
        """
        Starts the monitor.
        """
        pass

    @abstractmethod
    def stop(self):
        """
        Stops the monitor.
        """
        pass