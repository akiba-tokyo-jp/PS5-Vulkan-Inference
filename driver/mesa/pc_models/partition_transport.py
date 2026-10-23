# SPDX-License-Identifier: MIT
"""In-memory CPU partition/transport and assumed-cost model; no network API."""
import hashlib
import json
import math
from pc_models.queue_contract import AdmissionError


def seal(message):
    result=dict(message)
    result.pop('sha256',None)
    result['sha256']=hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return result


class PartitionJob:
    def __init__(self,left,right,nodes,epoch):
        m,k=len(left),len(right)
        n=len(right[0]) if right else 0
        if not (0<m<=256 and 0<n<=256 and 0<k<=256 and 1<=nodes<=m and type(epoch)==int and epoch>=0):
            raise AdmissionError('Invalid bounded partition extent/epoch')
        if any(len(row)!=k for row in left) or any(len(row)!=n for row in right) or not all(math.isfinite(v) for matrix in [left,right] for row in matrix for v in row):
            raise AdmissionError('Invalid matrix shape or numerical inputs')
        self.left,self.right=[list(row) for row in left],[list(row) for row in right]
        self.epoch,self.n,self.failed=epoch,n,False
        self.tasks=[dict(id=node,epoch=epoch,first=m*node//nodes,last=m*(node+1)//nodes) for node in range(nodes)]
        self.received={}

    def CPU_worker(self,node):
        task=self.tasks[node]
        rows=[[sum(a*b for a,b in zip(row,column)) for column in zip(*self.right)] for row in self.left[task['first']:task['last']]]
        return seal(dict(task,rows=rows))

    def accept(self,message):
        if self.failed: raise AdmissionError('Partition job already faulted')
        try:
            node=message['id']
            task=self.tasks[node] if type(node)==int and 0<=node<len(self.tasks) else None
            valid=(task is not None and set(message)=={'id','epoch','first','last','rows','sha256'} and
                all(message[field]==task[field] for field in task) and seal(message)['sha256']==message['sha256'] and
                len(message['rows'])==task['last']-task['first'] and
                all(len(row)==self.n and all(math.isfinite(v) for v in row) for row in message['rows']))
            if not valid: raise ValueError('Partition message failed validation')
            if node in self.received and self.received[node]!=message:
                raise ValueError('Conflicting duplicate partition')
        except (KeyError,TypeError,ValueError,OverflowError):
            self.failed=True
            raise AdmissionError('Invalid/stale/corrupt partition; no result publication') from None
        # Snapshot ownership; a caller cannot mutate an accepted message later.
        self.received[node]=json.loads(json.dumps(message))

    def finish(self):
        if self.failed or len(self.received)!=len(self.tasks):
            self.failed=True
            raise AdmissionError('A missing/failed node prevents result publication')
        return [list(row) for node in range(len(self.tasks)) for row in self.received[node]['rows']]


def assumed_cost(m,n,k,nodes,rate_FLOPS,bandwidth_bytes_per_s,latency_s):
    values=[rate_FLOPS,bandwidth_bytes_per_s,latency_s]
    if not all(math.isfinite(v) for v in values) or rate_FLOPS<=0 or bandwidth_bytes_per_s<=0 or latency_s<0:
        raise AdmissionError('Cost inputs must be explicit finite assumptions')
    if not all(type(v)==int and 0<v<=4096 for v in [m,n,k,nodes]) or nodes>m:
        raise AdmissionError('Invalid cost-model dimensions')
    upload=4*(m*k+nodes*k*n)  # Row partitions; weights replicated per worker.
    gather=4*m*n
    compute=2*((m+nodes-1)//nodes)*n*k/rate_FLOPS
    communication=(upload+gather)/bandwidth_bytes_per_s+2*nodes*latency_s
    return dict(upload_bytes=upload,gather_bytes=gather,assumed_compute_s=compute,
                assumed_communication_s=communication,assumed_total_s=compute+communication,
                overlap_assumed=False,measured_hardware_performance=False)
