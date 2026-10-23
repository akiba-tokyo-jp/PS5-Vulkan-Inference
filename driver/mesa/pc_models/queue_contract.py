# SPDX-License-Identifier: MIT
"""CPU ownership/dependency model; no native queue or shader backend."""
from dataclasses import dataclass,field


class AdmissionError(ValueError):
    pass


@dataclass(frozen=True)
class Ticket:
    queue:str
    sequence:int


@dataclass(eq=False)
class Buffer:
    values:list
    users:set=field(default_factory=set)
    retained:bool=False
    released:bool=False
    writer:Ticket|None=None

    def free(self):
        if self.users or self.retained or self.released:
            raise AdmissionError('Buffer ownership does not permit release')
        self.released=True


@dataclass
class Work:
    ticket:Ticket
    dependencies:set
    inputs:tuple
    output:Buffer
    operation:object
    visibility:bool


class QueueModel:
    native_async_supported=False
    native_shader_abi=None
    hardware_overlap=None

    def __init__(self,queues=('graphics',),max_work=4096):
        if type(max_work)!=int or not 1<=max_work<=4096:
            raise AdmissionError('Invalid CPU work budget')
        self.max_work=max_work
        self.queues={name:[] for name in queues}
        self.known={}
        self.completed=set()
        self.failed=False
        self.completion_order=[]

    def submit(self,queue,inputs,output,operation,dependencies=(),visibility=True,accept=True):
        # The submission owns this immutable resource inventory independently
        # of any list the caller may subsequently mutate.
        inputs=tuple(inputs)
        if self.failed or queue not in self.queues:
            raise AdmissionError('Queue is unavailable')
        if len(self.known)>=self.max_work:
            raise AdmissionError('CPU work budget exhausted before ownership transfer')
        dependencies=set(dependencies)
        if not dependencies<=set(self.known):
            raise AdmissionError('Dependency ticket is unknown')
        if output in inputs:
            raise AdmissionError('In-place aliasing needs a separate hazard contract')
        resources=set((*inputs,output))
        if any(item.released or item.retained for item in resources) or output.users:
            raise AdmissionError('Resource ownership is unavailable')
        previous=self.queues[queue][-1] if self.queues[queue] else None
        if previous:
            dependencies.add(previous)
        ticket=Ticket(queue,len(self.queues[queue])+1)
        self.queues[queue].append(ticket)
        self.known[ticket]=Work(ticket,dependencies,inputs,output,operation,visibility)
        for item in resources:
            item.users.add(ticket)
        output.writer=ticket
        if accept is not True:
            self.fail()
            raise AdmissionError('Ambiguous or rejected native-style submission retains ownership')
        return ticket

    def _covers(self,dependencies,ticket):
        pending=list(dependencies)
        seen=set()
        while pending:
            current=pending.pop()
            if current==ticket:
                return True
            if current not in seen:
                seen.add(current)
                pending.extend(self.known[current].dependencies)
        return False

    def step(self):
        if self.failed:
            return False
        for ticket,work in self.known.items():
            if ticket in self.completed or not work.dependencies<=self.completed:
                continue
            if any(item.writer and item.writer!=ticket and
                   (not work.visibility or not self._covers(work.dependencies,item.writer)) for item in work.inputs):
                self.fail()
                raise AdmissionError('Producer completion and visibility handoff are required')
            try:
                result=list(work.operation(*[list(item.values) for item in work.inputs]))
            except Exception:
                self.fail()
                raise
            work.output.values=result
            self.completed.add(ticket)
            self.completion_order.append(ticket)
            for item in set((*work.inputs,work.output)):
                item.users.discard(ticket)
            return True
        return False

    def wait(self,ticket,max_steps=4096):
        if type(max_steps)!=int or not 0<=max_steps<=4096:
            raise AdmissionError('Invalid bounded CPU wait budget')
        if ticket not in self.known:
            raise AdmissionError('Wait ticket is unknown')
        for _ in range(max_steps):
            if ticket in self.completed:
                return True
            if not self.step():
                break
        return ticket in self.completed

    def fail(self):
        self.failed=True
        for ticket,work in self.known.items():
            if ticket not in self.completed:
                for item in set((*work.inputs,work.output)):
                    item.retained=True

    def ordinary_close(self):
        # CPU-model lifecycle only. This does not invoke any OS/native close API.
        for work in self.known.values():
            for item in set((*work.inputs,work.output)):
                item.users.clear()
                item.retained=False
                item.released=True
