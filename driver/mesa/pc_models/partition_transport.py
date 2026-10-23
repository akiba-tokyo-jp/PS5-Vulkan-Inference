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
            fields={'id','epoch','first','last','rows','sha256'}
            if type(message)!=dict or len(message)!=len(fields) or any(type(key)!=str for key in message) or set(message)!=fields:
                raise ValueError('Invalid primitive message fields')
            node=message['id']
            task=self.tasks[node] if type(node)==int and 0<=node<len(self.tasks) else None
            if task is None or any(type(message[field])!=int or message[field]!=task[field] for field in task):
                raise ValueError('Invalid/stale partition identity')
            supplied_hash=message['sha256']
            if type(supplied_hash)!=str or len(supplied_hash)!=64 or any(c not in '0123456789abcdef' for c in supplied_hash):
                raise ValueError('Invalid digest representation')
            source_rows=message['rows']
            row_count=task['last']-task['first']
            if type(source_rows)!=list or len(source_rows)!=row_count:
                raise ValueError('Invalid bounded row inventory')
            rows=[]
            for r in range(row_count):
                source_row=source_rows[r]
                if type(source_row)!=list or len(source_row)!=self.n:
                    raise ValueError('Invalid bounded row extent')
                row=[]
                for c in range(self.n):
                    value=source_row[c]
                    # Exact primitives only; bounded integers avoid unbounded
                    # decimal serialization and custom numeric callbacks.
                    if type(value) not in (int,float) or (type(value)==int and value.bit_length()>63) or not math.isfinite(value):
                        raise ValueError('Invalid bounded primitive scalar')
                    row.append(value)
                rows.append(row)
            # Hash and retain only this bounded owned snapshot. No serialization
            # or recursive traversal of the original caller structure occurs.
            snapshot=dict(task,rows=rows,sha256=supplied_hash)
            if seal(snapshot)['sha256']!=supplied_hash:
                raise ValueError('Partition digest mismatch')
            if node in self.received and self.received[node]!=snapshot:
                raise ValueError('Conflicting duplicate partition')
        except (KeyError,TypeError,ValueError,OverflowError,IndexError,RecursionError,MemoryError):
            self.failed=True
            raise AdmissionError('Invalid/stale/corrupt partition; no result publication') from None
        self.received[node]=snapshot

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
