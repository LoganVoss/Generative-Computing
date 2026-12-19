"""Emit the eight documented CSV fields of a trusted triple packet."""
from decimal import Decimal as D, localcontext
from pathlib import Path
import sys


def reconstruct(data):
    if data[:4]!=b'ZWT1' or (len(data)-4)%13:
        raise ValueError('incomplete triple packet')
    rows = ['radius_pc,expansion_vel,n_HI_ring_cm-3,t_exp_paper_Myr,dot_e_paper_1e-28,SN_weaver,SN_num,p_rad_cgs']
    with localcontext() as ctx:
        ctx.prec = 50
        pi = D('3.1415926535897932384626433832795028841971693993751')
        for pos in range(4,len(data),13):
            word = int.from_bytes(data[pos:pos+13],'big')
            # Three ten-digit significands and two one-bit exponent choices.
            r,rem = divmod(word,1<<70)
            v,rem = divmod(rem,1<<36)
            n,signs = divmod(rem,4)
            r = D(r).scaleb(-7)
            v = D(v).scaleb(-9+(signs>>1))
            n = D(n).scaleb(-11+(signs&1))
            t = 1800*r/(3154*v)
            e = 11700*v*v*n/(3154*t)
            w = D('1.2e-8')*r**3*n*v**2
            p = D('8.424e36')*pi*r**3*n*v
            rows.append(f'{r:.3f},{v:.4f},{n:.6f},{t:.6f},{e:.6f},{w:.6f},{w/2:.6f},{p:.6e}')
    return ('\n'.join(rows)+'\n').encode('ascii')


if __name__=='__main__':
    sys.stdout.buffer.write(reconstruct(Path(sys.argv[1]).read_bytes()))
