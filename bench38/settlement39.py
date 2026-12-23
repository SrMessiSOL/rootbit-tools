"""Portable unsigned fixture stream for independent signed LiteSVM adapters."""
import struct
import sys


def rows(name, count=100000):
    if name not in ('swap','stake','repay','fill') or count != 100000:
        raise ValueError('expected an agreed operation and 100000 cases')
    for i in range(count+2):
        n = (1 + i*7919 % count) * (10 if name == 'fill' else 1)
        if name == 'swap':
            q = 750000*n*997 // (250000000+n*997)
            value = 250000+n*3//1000
        elif name == 'stake':
            q, value = n, 250000+n
        elif name == 'repay':
            q, value = n*3, 250000-n
        else:
            q, value = n//10, 250000-n//10
        accepted = i < count
        outputs = (value,250000+n,1000000-n,750000-q,100+q) if accepted else (0,)*5
        yield struct.pack('<9Q',1,0 if i == count else n,q+(i == count+1),
                          accepted,*outputs)


if __name__ == '__main__':
    for row in rows(sys.argv[1]):
        sys.stdout.buffer.write(row)
