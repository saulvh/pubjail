import struct
ALLOW,DENY,MISSING,KILL=0x7fff0000,0x50001,0x50026,0x80000000
REFUSED=[101,155,165,166,175,176,246,248,249,250,272,298,304,308,310,311,313,320,321,323,425,426,427,428,429,430,431,432,433,442,467]
def rules():
    out=[]
    def add(code,k,yes=0,no=0): out.append(struct.pack('HBBI',code,yes,no,k))
    def load(offset): add(0x20,offset)
    def equal(k,result): add(0x15,k,0,1); add(6,result)
    load(4); add(0x15,0xC000003E,1,0); add(6,KILL)
    load(0); add(0x35,0x40000000,0,1); add(6,DENY)
    for n in REFUSED: equal(n,DENY)
    equal(435,MISSING)
    add(0x15,41,0,7); load(16)
    for n,left in ((1,4),(2,3),(10,2),(16,1)): add(0x15,n,left,0)
    add(6,DENY); add(6,ALLOW)
    add(0x15,53,0,4); load(16); add(0x15,1,1,0); add(6,DENY); add(6,ALLOW)
    add(0x15,56,0,4); load(16); add(0x45,0x7E020000,0,1); add(6,DENY); add(6,ALLOW)
    add(0x15,16,0,5); load(24); add(0x15,0x5412,1,0); add(0x15,0x541C,0,1); add(6,DENY); add(6,ALLOW)
    add(6,ALLOW)
    return b''.join(out)
