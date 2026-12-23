"""RB 6.1 statement records with interned operands and prefix expression trees."""
import ast
from struct import pack
from . import codec

MAGIC = b"RB\x06\x01"
HEADS = "program input account callee pda fn require if else end let var invoke accept STORE close prove invariant ensures".split()
OPS = [ast.Add,ast.Sub,ast.Mult,ast.Div,ast.Mod,ast.BitAnd,ast.BitOr,ast.BitXor,
       ast.Eq,ast.NotEq,ast.Lt,ast.LtE,ast.Gt,ast.GtE]
SIGNS = "+ - * / % & | ^ == != < <= > >=".split()

def encode(source,metadata=None,origins=None):
    from .language import expression
    from .frontend import lower
    from .wide import lower as lower_wide
    source=lower_wide(lower(source,metadata,origins),origins)
    pool = {}
    def sym(s):
        i = pool.setdefault(s,len(pool))
        if i >= 65535: raise ValueError("symbol table full")
        return pack("<H",i)
    def tree(n):
        if isinstance(n,ast.Constant):
            if type(n.value) is int and 0<=n.value<2**64:return pack("<BQ",1,n.value)
            if isinstance(n.value,str):return b'\x02'+sym(n.value)
        if isinstance(n,ast.Name):return b'\x03'+sym(n.id)
        if isinstance(n,ast.Attribute):return b'\x04'+sym(n.attr)+tree(n.value)
        if isinstance(n,ast.List):return bytes([5,len(n.elts)])+b''.join(map(tree,n.elts))
        if isinstance(n,ast.Call) and not n.keywords:
            return bytes([6,len(n.args)])+tree(n.func)+b''.join(map(tree,n.args))
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:
            return bytes([16+OPS.index(type(n.op))])+tree(n.left)+tree(n.right)
        if isinstance(n,ast.Compare) and len(n.ops)==1 and type(n.ops[0]) in OPS:
            return bytes([16+OPS.index(type(n.ops[0]))])+tree(n.left)+tree(n.comparators[0])
        raise ValueError("unsupported binary expression")
    records=bytearray()
    for line,row in enumerate(codec.decode(codec.encode(source)),1):
        if not row:continue
        head=row[0] if row[0] in (HEADS[:14]+["close","prove","invariant","ensures"]) else "STORE"
        pre=row[1:] if head!="STORE" else row
        expr=post=[]
        if head in ("require","prove","invariant","ensures","if","invoke","close"):
            expr,pre=pre,[]
            if head in ("invoke","close"):expr=row
            if head=="require" and "else" in expr:
                i=expr.index("else")
                expr,post=expr[:i],expr[i:]
        elif head in ("STORE","let","var","pda","fn"):
            i=pre.index("=")+1
            pre,expr=pre[:i],pre[i:]
        if len(pre)+len(post)>65535: raise ValueError("statement too large")
        records.extend(pack("<BIHHB",HEADS.index(head),line,len(pre),len(post),bool(expr)))
        records.extend(b''.join(map(sym,pre+post)))
        if expr:records.extend(tree(expression(expr)))
    blob=MAGIC+pack("<H",len(pool))+b''.join(pack("<H",len(s.encode()))+s.encode() for s in pool)+records
    if len(blob)>codec.MAX_SOURCE:raise ValueError("IR too large")
    return blob

def decode(blob):
    if len(blob)>codec.MAX_SOURCE or not blob.startswith(MAGIC):raise ValueError("invalid IR")
    pos=len(MAGIC)
    def take(n):
        nonlocal pos
        pos+=n
        if pos>len(blob):raise ValueError("truncated IR")
        return blob[pos-n:pos]
    def num(n=2):return int.from_bytes(take(n),"little")
    pool=[take(num()).decode() for _ in range(num())]
    def sym():
        i=num()
        if i>=len(pool):raise ValueError("invalid symbol")
        return pool[i]
    def tree(depth=0):
        nonlocal count
        count+=1
        if count>256 or depth>128:raise ValueError("IR expression limit")
        child=lambda:tree(depth+1)
        tag=num(1)
        if tag==1:return ast.Constant(num(8))
        if tag==2:return ast.Constant(sym())
        if tag==3:return ast.Name(sym(),ast.Load())
        if tag==4:
            attr=sym()
            return ast.Attribute(child(),attr,ast.Load())
        if tag in (5,6):
            size=num(1)
            if tag==5:return ast.List([child() for _ in range(size)],ast.Load())
            return ast.Call(child(),[child() for _ in range(size)],[])
        if 16<=tag<16+len(OPS):
            op=OPS[tag-16]()
            if tag<24:return ast.BinOp(child(),op,child())
            return ast.Compare(child(),[op],[child()])
        raise ValueError("invalid expression opcode")
    rows=[]
    while pos<len(blob):
        tag,line,n,m,has=num(1),num(4),num(),num(),num(1)
        if tag>=len(HEADS) or not len(rows)<line<=codec.MAX_SOURCE or has>1:
            raise ValueError("invalid statement record")
        head=HEADS[tag]
        pre,post=[sym() for _ in range(n)],[sym() for _ in range(m)]
        count=0
        expr=[tree()] if has else []
        if head in ("invoke","close"):
            if not expr or not isinstance(expr[0],ast.Call) or not isinstance(expr[0].func,ast.Name) or expr[0].func.id!=head:
                raise ValueError("invalid CPI")
        if has != (head in ("if","require","prove","invariant","ensures","STORE","pda","fn","let","var","invoke","close")) or (post and head!="require"):
            raise ValueError("invalid operands")
        if head in ("invoke","require","prove","invariant","ensures","if","close") and pre:raise ValueError("unexpected prefix")
        if head=="STORE" and (not pre or pre[0] in (HEADS[:14]+["close","prove","invariant","ensures"])):raise ValueError("invalid store")
        rows.extend([()]*(line-len(rows)-1))
        rows.append(([] if head=="STORE" else [head])+pre+expr+post)
    return rows
