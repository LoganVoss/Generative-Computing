"""Serialize the certified catalog triples. This targets an eight-column CSV view only."""
import io
import json
import lzma
from pathlib import Path
from hashlib import sha256
from decimal import Decimal as D
import zipfile
import sys
from triples_reader import reconstruct


def encode(triples):
    raw = bytearray(b'ZWT1')
    for xyz in triples:
        values = list(map(D,xyz))
        exp = [v.adjusted() for v in values]
        mantissas = [v.scaleb(9-i) for v,i in zip(values,exp)]
        assert all(m == int(m) and 10**9<=m<10**10 for m in mantissas)
        r,v,n = map(int,mantissas)
        a,b,c = exp
        assert a==2 and b in (0,1) and c in (-2,-1)
        word = (r<<70) | (v<<36) | (n<<2) | (b<<1) | (c+2)
        raw += word.to_bytes(13,'big')
    return bytes(raw)


def audit():
    root = Path(__file__).resolve().parent
    out = root/'results'
    w = json.loads((out/'witness.json').read_text())
    src = (root/'data'/'m31_bubble_catalog_final_yes_118.tab').read_text()
    header,*rows = src.splitlines()
    ids = [header.split().index(f) for f in w['fields']]
    target = ('\n'.join([','.join(w['fields'])]+[','.join(r.split()[i] for i in ids) for r in rows])+'\n').encode()
    record = encode(w['ten_significant_digit_triples_in_input_order'])
    assert reconstruct(record)==target
    reader = (root/'triples_reader.py').read_bytes()
    main = reader.split(b"if __name__=='__main__':")[0] + b"""import zipfile
with zipfile.ZipFile(sys.argv[0]) as z:
    sys.stdout.buffer.write(reconstruct(z.read('data')))
"""
    f = io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        z.writestr(zipfile.ZipInfo('__main__.py'),main,zipfile.ZIP_DEFLATED)
        z.writestr(zipfile.ZipInfo('data'),record)
        comp = z.getinfo('__main__.py').compress_size
    app = f.getvalue()
    columnar = ('\n'.join([','.join(w['fields'])]+[','.join(r.split()[i] for r in rows) for i in ids])+'\n').encode()
    stats = {'scope':'Eight-column CSV projection only, after metadata access',
             'target_sha256':sha256(target).hexdigest(),'target_B':len(target),
             'xz_B':len(lzma.compress(target)), 'columnwise_xz_B':len(lzma.compress(columnar)),
             'packet_B':len(record),'magic_B':4, 'rows':len(rows), 'row_B':13,
             'reader_B':len(reader), 'packet_and_source_B':len(reader)+len(record),
             'deflated_reader_B':comp, 'zip_overhead_B':len(app)-len(record)-comp,
             'pyz_B':len(app),'pyz_sha256':sha256(app).hexdigest()}
    for name,data in [('triples.json',(json.dumps(stats,indent=2)+'\n').encode()),
                      ('triples.zwt',record), ('triples.pyz',app)]:
        path = out/name
        if sys.argv[1:]==['record'] and not path.exists():
            path.write_bytes(data)
        assert path.read_bytes()==data
    print(json.dumps(stats,indent=2))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('run with assertions enabled')
    audit()
