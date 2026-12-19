"""Adversarial tests for training optimizer, residuals and reader."""
from itertools import permutations
from random import Random
import json
import unittest
from run import HERE, digest, read, encode, literal, verify, render, np
from search import plan, mask
from reader import decode


class Tests(unittest.TestCase):
    def test_dependency_optimizer(self):
        # Exhaust every serialization order as an independent optimum oracle.
        random=Random(3087)
        for _ in range(64):
            n=random.randrange(2,7)
            costs=[random.randrange(2,30) for _ in range(n)]
            choices=[]
            for j in range(n):
                keys=[chr(65+i) for i in range(n) if i!=j]
                choices.append([random.choice(keys),'+'+random.choice(keys)+random.choice(keys)])
            result=plan(costs,choices)[0]
            opt=10**8
            for path in permutations(range(n)):
                have=total=0
                for j in path:
                    total+=6+min([costs[j]]+[len(c) for c in choices[j] if not mask(c)&~have])
                    have|=1<<j
                opt=min(total,opt)
            self.assertEqual(result,opt)

    def test_injected_edits(self):
        _,rows,meta=read('test')
        rows=rows[:1]
        name,_,specs=meta['records'][0]
        rows[0][0][0,0]=-0.0
        rows[0][7][0,0]+=5
        raw=render(meta['keys'],rows[0])
        meta['records']=[(name,digest(raw),specs)]
        frozen=json.loads((HERE/'results/freeze.json').read_text())
        actions=frozen['modes']['full'][1]
        wire,d=encode(rows,meta,actions,[literal(rows,j) for j in range(10)])
        self.assertGreater(d['ledger']['patches_xz'],0)
        self.assertEqual(sum(s['unequal_bytes']!=0 for s in d['slots']),2)
        verify(wire,{name:raw})

    def test_malformed(self):
        wire=(HERE/'results/test.zma').read_bytes()
        for data in (wire[:-10],wire+b'!',b'ZBAD'+wire[4:]):
            with self.assertRaises((ValueError,IndexError)):
                list(decode(data))


if __name__=='__main__':
    unittest.main()
