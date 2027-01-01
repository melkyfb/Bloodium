"""Generate an original minimal static TrueType test font (one rectangular A glyph)."""
import struct
def pack(fmt,*v):return struct.pack('>'+fmt,*v)
def ttf():
    head=pack('IIIIHHQQhhhhHHhhh',0x10000,0x10000,0,0x5f0f3cf5,0,1000,0,0,0,0,600,700,0,8,2,0,0)
    hhea=pack('IhhhHhhhhhhhhhhhH',0x10000,800,-200,0,600,0,0,600,1,0,0,0,0,0,0,0,2)
    maxp=pack('IH'+'H'*13,0x10000,2,4,1,0,0,2,0,0,0,0,0,0,0,0)
    glyf=pack('hhhhhHH',1,100,0,500,700,3,0)+bytes([1,1,1,1])+pack('hhhhhhhh',100,400,0,-400,0,0,700,0)
    assert len(glyf)%2==0
    loca=pack('HHH',0,0,len(glyf)//2)
    hmtx=pack('HhHh',600,0,600,100)
    fmt4=pack('HHHHHHH',4,32,0,4,4,1,0)+pack('HHHHHHHHH',65,65535,0,65,65535,65472,1,0,0)
    cmap=pack('HHHHI',0,1,3,1,12)+fmt4
    tables={b'head':head,b'hhea':hhea,b'maxp':maxp,b'glyf':glyf,b'loca':loca,b'hmtx':hmtx,b'cmap':cmap}
    out=bytearray(pack('IHHHH',0x10000,7,64,2,48));offset=12+16*len(tables)
    for tag,data in sorted(tables.items()):
        pad=data+b'\0'*((-len(data))%4);check=sum(struct.unpack('>'+('I'*(len(pad)//4)),pad))&0xffffffff
        out+=tag+pack('III',check,offset,len(data));offset+=len(pad)
    for tag,data in sorted(tables.items()):out+=data+b'\0'*((-len(data))%4)
    return bytes(out)
if __name__=='__main__':print(ttf().hex())

def woff():
    """WOFF1 wrapper of the synthetic TTF; compress only where it is smaller."""
    import zlib
    raw=ttf()
    flavor,count,*_=struct.unpack_from('>IHHHH',raw)
    directory=bytearray()
    tables=bytearray()
    offset=44+count*20
    for i in range(count):
        tag,checksum,start,length=struct.unpack_from('>4sIII',raw,12+16*i)
        data=raw[start:start+length]
        packed=zlib.compress(data,9)
        if len(packed)>=len(data):packed=data
        directory+=struct.pack('>4sIIII',tag,offset,len(packed),length,checksum)
        padded=packed+b'\0'*((-len(packed))%4)
        tables+=padded
        offset+=len(padded)
    return struct.pack('>4sIIHHIHHIIIII',b'wOFF',flavor,offset,count,0,len(raw),1,0,0,0,0,0,0)+directory+tables


def woff2():
    """Static null-transform wrapper of ttf(); reference Brotli encoder, q9, w16.
    Directory is reversed to exercise SFNT table sorting. No runtime native codec.
    """
    return bytes.fromhex("774f463200010000000000b800070000000001580000007a0001000000000000000000000000000000000000000000000420cb06030802240136ca22002ca21a00995875dbdd3b7868a609ec058324b1b7e4c6230ce120c3c64b3b5b9e68186000dc5dd2df47c3c96e94f06c3ac47dd370c8238f5392d496765d2b7cfd83abf3d17ad1002463b0add71a00bf710aa528f498b7ef69cfc1a5a104b63d21c2f055c2be2489e005fc27327bd8d59ee0e8447f79ee553eea5e05")


def woff2_transformed():
    """Independently encoded transformed glyf/loca wrapper of the original A fixture."""
    return bytes.fromhex("774f463200010000000000bc000700000000015800000079000100000000000000000000000000000000000000000000002c0a22360136022403080b06000420621c0099f8dfced7fbafbbeeaa0b34c12099d86c124208c10c0732fe663b6d6201e9ba6fd0df539a14586013cf38dd26c34bd021747b8c8e88f0f98bdfff66375020749a5a5f977b4c7f01924e9d2015a5844f50aeb1ac7d76efcbbd3e6dfe2ffbc0cd9b074ad74b38d67d286cf27bd4a074e3823838c6e502000000")
