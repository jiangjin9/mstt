# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from abc import ABC, abstractmethod
from collections import deque
from threading import RLock

from msprobe.utils.constants import MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.toolkits import register


class BaseComponent(object):
    """
    Methods that need to be implemented:
        activate: Called when service.start() is invoked.
        deactivate: Called when service.stop() is invoked.
    """

    def __init__(self, priority=100):
        self.activated = False
        self.priority = priority

    @property
    def is_activated(self):
        return self.activated

    def activate(self, *args, **kwargs):
        pass

    def deactivate(self, *args, **kwargs):
        pass

    def do_activate(self):
        if self.activated:
            return
        self.activate()
        self.activated = True

    def do_deactivate(self):
        if not self.activated:
            return
        self.deactivate()
        self.activated = False


class ProducerComp(BaseComponent, ABC):
    """
    A ProducerComp can generate data.
        If the data is passively generated (e.g., when a consumer applies the data), implement "load_data".
        If the data is actively generated (e.g., when an interest event occurs),
            call "publish" to send it to subscribers.
    """

    def __init__(self, priority):
        super(ProducerComp, self).__init__(priority)
        self.output_buffer = deque()
        self.subscribers = set()

    @property
    def is_ready(self):
        return len(self.output_buffer) > 0

    @abstractmethod
    def load_data(self):
        pass

    def publish(self, data, msg_id=0):
        """
        Wrap the data and pack it into the output buffer.
        """
        self.output_buffer.append([self, data, msg_id])
        Scheduler().enqueue([self])

    def on_subscribe(self, comp):
        if not isinstance(comp, ConsumerComp):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "Only ConsumerComp can subscribe to ProducerComp.")
        self.subscribers.add(comp)

    def retrieve(self):
        if self.output_buffer:
            return self.output_buffer.popleft()
        else:
            return None

    def do_load_data(self):
        if self.output_buffer:
            return
        data = self.load_data()
        if data:
            self.publish(data)

    def get_subscribers(self):
        return self.subscribers


class ConsumerComp(BaseComponent, ABC):
    """
    A ConsumerComp can consume data.
    Call "subscribe" to subscribe data from a ProducerComp.
    Implement "consume" to process data.
    """

    def __init__(self, priority):
        super(ConsumerComp, self).__init__(priority)
        self.dependencies = {}

    def subscribe(self, comp):
        if not isinstance(comp, ProducerComp):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "Only ProducerComp can subscribe to ConsumerComp.")
        if self.is_activated:
            raise MsprobeException(
                MsgConst.INVALID_DATA_TYPE, f"Component {comp} must be subscribed before activation."
            )
        if self.is_cycle(comp):
            raise MsprobeException(MsgConst.RISK_ALERT, "Cycle dependency detected! Subscription denied.")
        comp.on_subscribe(self)
        if comp not in self.dependencies:
            self.dependencies[comp] = None

    @abstractmethod
    def consume(self, packages):
        pass

    def is_cycle(self, comp, visited=None, stack=None):
        if visited is None:
            visited = set()
        if stack is None:
            stack = set()
        if comp in stack:
            return True
        if comp in visited:
            return False
        visited.add(comp)
        stack.add(comp)
        if isinstance(comp, ConsumerComp):
            for producer in comp.dependencies:
                if self.is_cycle(producer, visited, stack):
                    return True
        stack.remove(comp)
        return False

    def on_receive(self, package):
        try:
            self.dependencies[package[0]] = package
        except Exception as e:
            raise MsprobeException(
                MsgConst.PARSING_FAILED,
                "The first element in the data (self.output_buffer) published by the producer must be itself.",
            ) from e

    def get_empty_dependencies(self):
        dependencies_list = []
        for k, v in self.dependencies.items():
            if v is None:
                dependencies_list.append(k)
        return dependencies_list

    def do_consume(self):
        """
        Encapsulate the data in "dependencies" and invoke it using "consume".
        """
        if self.get_empty_dependencies():
            return
        packages = []
        for key in self.dependencies:
            packages.append(self.dependencies[key])
            self.dependencies[key] = None
        self.consume(packages)


class Component:
    _component_type_map = {}

    @classmethod
    def register(cls, name):
        return register(name, cls._component_type_map)

    @classmethod
    def get(cls, name):
        return cls._component_type_map.get(name)


class Scheduler:
    _instance = None
    _lock = RLock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.comp_ref = {}
        self.queue = deque()
        self.enqueued = set()
        self.is_in_loop = False
        self._initialized = True

    def add(self, components):
        for comp in components:
            if comp in self.comp_ref:
                self.comp_ref[comp] += 1
            else:
                self.comp_ref[comp] = 1
                comp.do_activate()
            self.enqueue([comp])
        self.run_loop()

    def remove(self, components):
        for comp in components:
            if comp not in self.comp_ref:
                continue
            if self.comp_ref[comp] > 1:
                self.comp_ref[comp] -= 1
            else:
                comp.do_deactivate()
                del self.comp_ref[comp]

    def enqueue(self, comps):
        for comp in comps:
            if comp not in self.enqueued:
                self.queue.append(comp)
                self.enqueued.add(comp)

    def run_loop(self):
        if self.is_in_loop:
            return
        self.is_in_loop = True
        try:
            while self.queue:
                comp = self.queue.popleft()
                self.enqueued.remove(comp)
                if isinstance(comp, ConsumerComp):
                    self._schedule_consumer(comp)
                if isinstance(comp, ProducerComp):
                    self._schedule_producer(comp)
        finally:
            self.is_in_loop = False

    def _schedule_producer(self, comp: ProducerComp):
        if not comp.is_ready:
            return
        package = comp.retrieve()
        if not package:
            return
        subscribers = comp.get_subscribers()
        if not subscribers:
            return
        for subscriber in subscribers:
            subscriber.on_receive(package)
            self.enqueue([subscriber])

    def _schedule_consumer(self, comp: ConsumerComp):
        dependencies = comp.get_empty_dependencies()
        if not dependencies:
            comp.do_consume()
            self.enqueue([comp])
            return
        for dependency in dependencies:
            dependency.do_load_data()
            if dependency.is_ready:
                self.enqueue([dependency])
