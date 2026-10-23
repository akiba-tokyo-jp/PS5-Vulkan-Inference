# SPDX-License-Identifier: MIT
"""CPU owned-buffer/read/decompression model; no special hardware API."""
import zlib
from pc_models.queue_contract import AdmissionError


class OwnedIO:
    def __init__(self,compressed_bytes,decoded_bytes,capacity):
        if not (0<compressed_bytes<=16*1024*1024 and 0<decoded_bytes<=capacity<=16*1024*1024):
            raise AdmissionError('I/O sizes exceed the bounded ownership contract')
        self.expected_read,self.expected_decoded,self.capacity=compressed_bytes,decoded_bytes,capacity
        self.state='reading'
        self.raw=bytearray()
        self.decoded=None
        self.pending=None
        self.result=None
        self.retained=False
        self.counts=dict(read_chunks=0,decompress=0,compute=0)
        self.phase_cost_inputs=dict(load=0,decompress=0,compute=0)

    def fail(self,message):
        self.state='fault'
        self.retained=True
        raise AdmissionError(message)

    def cost(self,phase,duration):
        if type(duration)!=int or duration<0: self.fail('Invalid injected phase cost')
        self.phase_cost_inputs[phase]+=duration

    def append(self,data,duration=0):
        if self.state!='reading': raise AdmissionError('Read ownership is unavailable')
        if not isinstance(data,bytes) or not data or len(data)>self.expected_read-len(self.raw):
            self.fail('Read extent does not match the declared owned buffer')
        self.raw.extend(data)
        self.counts['read_chunks']+=1
        self.cost('load',duration)

    def finish_read(self,success=True):
        if self.state!='reading': raise AdmissionError('Read completion is out of order')
        if success is not True or len(self.raw)!=self.expected_read:
            self.fail('Read completion failed or is incomplete; retain ownership')
        self.state='compressed-ready'

    def decompress(self,duration=0,allocate=True):
        if self.state!='compressed-ready': raise AdmissionError('Decompression phase is unavailable')
        if allocate is not True: self.fail('Decoded-buffer allocation failed')
        self.counts['decompress']+=1
        try:
            decoder=zlib.decompressobj()
            body=decoder.decompress(bytes(self.raw),self.capacity+1)
        except zlib.error:
            self.fail('Compressed payload is invalid')
        if len(body)!=self.expected_decoded or len(body)>self.capacity or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            self.fail('Decoded output exceeds or violates the bounded payload contract')
        self.decoded=body
        self.cost('decompress',duration)
        self.state='ready'

    def begin_compute(self,operation,duration=0):
        if self.state not in ('ready','complete'): raise AdmissionError('Compute input is not ready')
        self.state='compute-pending'
        try: self.pending=bytes(operation(self.decoded))
        except Exception: self.fail('CPU compute callback failed; retain ownership')
        self.counts['compute']+=1
        self.cost('compute',duration)

    def complete_compute(self,success=True):
        if self.state!='compute-pending': raise AdmissionError('Compute completion is out of order')
        if success is not True: self.fail('Ambiguous compute completion; retain ownership')
        self.result,self.pending=self.pending,None
        self.state='complete'
        return self.result

    def release(self):
        if self.retained or self.state!='complete': raise AdmissionError('No proven completion for release')
        self.raw.clear()
        self.decoded=self.result=None
        self.state='released'

    def ordinary_close(self):
        # Model teardown, never an actual native close or retry.
        self.raw.clear()
        self.decoded=self.pending=self.result=None
        self.retained=False
        self.state='released'
