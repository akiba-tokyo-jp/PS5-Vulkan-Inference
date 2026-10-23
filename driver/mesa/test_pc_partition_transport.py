# SPDX-License-Identifier: MIT
import copy
import unittest
from unittest.mock import patch
from pc_models.partition_transport import PartitionJob,seal,assumed_cost
from pc_models.queue_contract import AdmissionError


class Partition(unittest.TestCase):
    def fixture(self,nodes=2):
        left=[[((r*3+k)%9-4)/4 for k in range(9)] for r in range(7)]
        right=[[((k*2+c)%7-3)/8 for c in range(5)] for k in range(9)]
        expected=[[0.0]*5 for _ in range(7)]
        for r in range(7):
            for c in range(5):
                for k in range(9): expected[r][c]+=left[r][k]*right[k][c]
        return PartitionJob(left,right,nodes,17),expected

    def test_two_and_four_workers_odd_partition_reference(self):
        for nodes in [2,4]:
            model,expected=self.fixture(nodes)
            for node in reversed(range(nodes)): model.accept(model.CPU_worker(node))
            self.assertEqual(model.finish(),expected)
            self.assertEqual(len(model.finish()),7)

    def test_duplicate_idempotence_and_message_snapshot(self):
        model,expected=self.fixture()
        first=model.CPU_worker(0)
        model.accept(first)
        model.accept(first)
        first['rows'][0][0]=999
        model.accept(model.CPU_worker(1))
        self.assertEqual(model.finish(),expected)

    def test_missing_or_failed_node_blocks_publication(self):
        model,_=self.fixture()
        model.accept(model.CPU_worker(0))
        with self.assertRaises(AdmissionError): model.finish()
        with self.assertRaises(AdmissionError): model.accept(model.CPU_worker(1))

    def test_stale_corrupt_out_of_range_shape_and_nonfinite(self):
        for mode in ['stale','corrupt','node','shape','nonfinite','unknown']:
            model,_=self.fixture()
            message=model.CPU_worker(0)
            if mode=='stale': message['epoch']-=1;message=seal(message)
            if mode=='corrupt': message['sha256']='0'*64
            if mode=='node': message['id']=100;message=seal(message)
            if mode=='shape': message['rows'].pop();message=seal(message)
            if mode=='nonfinite': message['rows'][0][0]=float('nan')
            if mode=='unknown': message['unreviewed']=True;message=seal(message)
            with self.assertRaises(AdmissionError): model.accept(message)
            with self.assertRaises(AdmissionError): model.finish()

    def test_conflicting_duplicate_rejected(self):
        model,_=self.fixture()
        message=model.CPU_worker(0)
        model.accept(message)
        changed=copy.deepcopy(message)
        changed['rows'][0][0]+=1
        with self.assertRaises(AdmissionError): model.accept(seal(changed))

    def test_cost_bounds_and_small_work_communication_penalty(self):
        fast=assumed_cost(128,128,128,4,1e12,1e9,0.0001)
        slow=assumed_cost(128,128,128,4,1e11,1e8,0.001)
        self.assertLess(fast['assumed_total_s'],slow['assumed_total_s'])
        self.assertFalse(fast['measured_hardware_performance'])
        single=assumed_cost(8,8,8,1,1e12,1e8,0.001)
        multi=assumed_cost(8,8,8,4,1e12,1e8,0.001)
        self.assertGreater(multi['assumed_total_s'],single['assumed_total_s'])
        for rate,bandwidth,latency in [(0,1,0),(1,0,0),(1,1,-1),(float('inf'),1,0)]:
            with self.assertRaises(AdmissionError): assumed_cost(8,8,8,2,rate,bandwidth,latency)

    def test_bounded_primitive_validation_precedes_hashing_and_latches(self):
        nested=0
        for _ in range(3000): nested=[nested]
        for mode in ['deep','outer-oversize','row-oversize','nonfinite','integer-oversize','digest-oversize','object']:
            model,_=self.fixture()
            message=model.CPU_worker(0)
            if mode=='deep': message['rows'][0][0]=nested
            if mode=='outer-oversize': message['rows']=[[]]*100000
            if mode=='row-oversize': message['rows'][0]=[0]*100000
            if mode=='nonfinite': message['rows'][0][0]=float('inf')
            if mode=='integer-oversize': message['rows'][0][0]=1<<100000
            if mode=='digest-oversize': message['sha256']='a'*100000
            if mode=='object': message['rows'][0][0]=object()
            with patch('pc_models.partition_transport.seal',side_effect=AssertionError('Unbounded input reached hashing')):
                with self.assertRaises(AdmissionError): model.accept(message)
            self.assertTrue(model.failed)
            self.assertFalse(model.received)
            with self.assertRaises(AdmissionError): model.finish()

    def test_owned_snapshot_survives_nested_caller_and_return_value_mutation(self):
        model,expected=self.fixture()
        for node in range(2):
            message=model.CPU_worker(node)
            model.accept(message)
            message['rows'][0].clear()
            message['rows'].clear()
            message['id']=999
        result=model.finish()
        self.assertEqual(result,expected)
        result[0][0]=999
        result.clear()
        self.assertEqual(model.finish(),expected)


if __name__=='__main__': unittest.main()
