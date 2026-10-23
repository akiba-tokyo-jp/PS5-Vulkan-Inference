# SPDX-License-Identifier: MIT
import unittest
from pc_models.queue_contract import AdmissionError,Buffer,QueueModel,Ticket


class Queues(unittest.TestCase):
    def test_serial_producer_consumer(self):
        model=QueueModel()
        source,middle,result=Buffer([1,2,3]),Buffer([]),Buffer([])
        first=model.submit('graphics',[source],middle,lambda values:[x*2 for x in values])
        second=model.submit('graphics',[middle],result,lambda values:[x+1 for x in values])
        self.assertTrue(model.wait(second))
        self.assertEqual(result.values,[3,5,7])
        self.assertEqual(model.completion_order,[first,second])

    def test_cross_queue_dependency_and_visibility(self):
        model=QueueModel(('compute','transfer'))
        source,middle,result=Buffer([1,2]),Buffer([]),Buffer([])
        producer=model.submit('transfer',[source],middle,lambda values:values)
        consumer=model.submit('compute',[middle],result,lambda values:[x+3 for x in values],dependencies=[producer])
        self.assertTrue(model.wait(consumer))
        self.assertEqual(result.values,[4,5])
        self.assertIsNone(model.hardware_overlap)
        self.assertFalse(model.native_async_supported)

    def test_missing_dependency_or_visibility_retains(self):
        for visibility,dependency in [(True,False),(False,True)]:
            model=QueueModel(('a','b'))
            source,middle,result=Buffer([2]),Buffer([]),Buffer([])
            producer=model.submit('a',[source],middle,lambda values:values)
            model.submit('b',[middle],result,lambda values:values,
                         dependencies=[producer] if dependency else [],visibility=visibility)
            with self.assertRaises(AdmissionError):
                while model.step(): pass
            self.assertTrue(result.retained)

    def test_no_release_before_proven_completion(self):
        model=QueueModel()
        source,result=Buffer([3]),Buffer([])
        ticket=model.submit('graphics',[source],result,lambda values:values)
        with self.assertRaises(AdmissionError): source.free()
        self.assertTrue(model.wait(ticket))
        source.free()
        self.assertTrue(source.released)

    def test_ambiguous_submit_latches_and_closes_without_retry(self):
        model=QueueModel()
        source,result=Buffer([3]),Buffer([])
        with self.assertRaises(AdmissionError):
            model.submit('graphics',[source],result,lambda values:values,accept=None)
        with self.assertRaises(AdmissionError): source.free()
        with self.assertRaises(AdmissionError):
            model.submit('graphics',[source],result,lambda values:values)
        model.ordinary_close()
        self.assertTrue(source.released and result.released)

    def test_unknown_dependency_rejects_without_taking_ownership(self):
        model=QueueModel()
        source,result=Buffer([3]),Buffer([])
        with self.assertRaises(AdmissionError):
            model.submit('graphics',[source],result,lambda values:values,dependencies=[Ticket('unknown',1)])
        self.assertFalse(source.users or result.users or model.known)

    def test_cpu_operation_failure_retains_work(self):
        model=QueueModel()
        source,result=Buffer([3]),Buffer([])
        model.submit('graphics',[source],result,lambda values:1/0)
        with self.assertRaises(ZeroDivisionError): model.step()
        self.assertTrue(source.retained and result.retained)

    def test_in_place_alias_rejected_before_ownership(self):
        model=QueueModel()
        source=Buffer([1])
        with self.assertRaises(AdmissionError):
            model.submit('graphics',[source],source,lambda values:values)
        self.assertFalse(source.users or model.known)

    def test_repeated_independent_lifetimes(self):
        for value in range(1024):
            model=QueueModel()
            source,result=Buffer([value]),Buffer([])
            ticket=model.submit('graphics',[source],result,lambda values:[values[0]*3+1])
            self.assertTrue(model.wait(ticket))
            self.assertEqual(result.values,[value*3+1])
            source.free()
            result.free()

    def test_deep_dependency_coverage_has_no_recursive_stack(self):
        model=QueueModel(max_work=2048)
        source=Buffer([1])
        tickets=[]
        for _ in range(1500):
            output=Buffer([])
            tickets.append(model.submit('graphics',[source],output,lambda values:values))
            source=output
        self.assertTrue(model._covers({tickets[-1]},tickets[0]))
        self.assertFalse(model._covers({tickets[-1]},Ticket('absent',1)))

    def test_work_and_wait_budget_reject_before_ownership(self):
        model=QueueModel(max_work=1)
        source,result,unused=Buffer([1]),Buffer([]),Buffer([])
        ticket=model.submit('graphics',[source],result,lambda values:values)
        with self.assertRaises(AdmissionError): model.submit('graphics',[result],unused,lambda values:values)
        self.assertFalse(unused.users)
        for budget in [-1,4097,True]:
            with self.assertRaises(AdmissionError): model.wait(ticket,budget)

    def test_caller_input_list_mutation_cannot_change_owned_inventory(self):
        for mutation in ['replace','clear','append']:
            model=QueueModel()
            source,replacement,result=Buffer([3]),Buffer([99]),Buffer([])
            replacement.free()
            inputs=[source]
            ticket=model.submit('graphics',inputs,result,lambda values:[n*2 for n in values])
            if mutation=='replace': inputs[0]=replacement
            if mutation=='clear': inputs.clear()
            if mutation=='append': inputs.append(replacement)
            self.assertEqual(model.known[ticket].inputs,(source,))
            with self.assertRaises(AdmissionError): source.free()
            self.assertTrue(model.wait(ticket))
            self.assertEqual(result.values,[6])
            self.assertFalse(source.users or replacement.users)
            self.assertTrue(replacement.released)
            source.free()


if __name__=='__main__':
    unittest.main()
