"""Standalone final verification: parse the built overlay APK's arsc and dump both
drawable chunks with proper string resolution. Mirrors what aapt2/AOSP would see."""
import zipfile, struct

APK = r'D:\AI Program\Workspace\keqing_night_clock\out\overlay_night_unsigned.apk'
z = zipfile.ZipFile(APK)
arsc = z.read('resources.arsc')

# global string pool
goff = 12
typ, hs1, sz1 = struct.unpack_from('<HHI', arsc, goff)
gcnt, gscnt, gflags, gsstart, gsstyles = struct.unpack_from('<IIIII', arsc, goff+8)
goffs_ = struct.unpack_from('<%dI' % gcnt, arsc, goff+28)
gbase = goff + gsstart
def gstr(i):
    p = gbase + goffs_[i]
    utf8 = bool(gflags & 0x100)
    if utf8:
        l1 = arsc[p]; p2 = p + (2 if l1 & 0x80 else 1)
        l2 = arsc[p2]
        if l2 & 0x80:
            n = ((l2 & 0x7f) << 8) | arsc[p2+1]; p3 = p2 + 2
        else:
            n = l2; p3 = p2 + 1
        return bytes(arsc[p3:p3+n]).decode('utf8','ignore')
    n = struct.unpack_from('<H', arsc, p)[0]
    return bytes(arsc[p+2:p+2+2*n]).decode('utf-16-le','ignore')

# package
pkg_off = 12 + sz1
hs2 = struct.unpack_from('<H', arsc, pkg_off+2)[0]
sz2 = struct.unpack_from('<I', arsc, pkg_off+4)[0]
pkg_end = pkg_off + sz2
name = arsc[pkg_off+12:pkg_off+268].decode('utf-16-le','ignore').split('\x00')[0]
print('package name:', name)
print('table size:', struct.unpack_from('<I', arsc, 4)[0], 'file:', len(arsc))

# key pool
typeStrings, lpt, keyStrings, lpk = struct.unpack_from('<IIII', arsc, pkg_off+268)
kp = pkg_off + keyStrings
kcnt, kscnt, kflags, ksstart, ksstyles = struct.unpack_from('<IIIII', arsc, kp+8)
koffs = struct.unpack_from('<%dI' % kcnt, arsc, kp+28)
kbase = kp + ksstart
def kstr(i):
    p = kbase + koffs[i]
    l1 = arsc[p]; p2 = p + (2 if l1 & 0x80 else 1)
    l2 = arsc[p2]
    if l2 & 0x80:
        n = ((l2 & 0x7f) << 8) | arsc[p2+1]; p3 = p2 + 2
    else:
        n = l2; p3 = p2 + 1
    return bytes(arsc[p3:p3+n]).decode('utf8','ignore')

# walk drawable chunks
poff = pkg_off + hs2
while poff + 8 <= pkg_end:
    t3, hs3, sz3 = struct.unpack_from('<HHI', arsc, poff)
    if poff + sz3 > pkg_end:
        break
    if t3 == 0x0201 and arsc[poff+8] == 3:
        ec = struct.unpack_from('<I', arsc, poff+12)[0]
        es = struct.unpack_from('<I', arsc, poff+16)[0]
        csz = struct.unpack_from('<I', arsc, poff+20)[0]
        cfg = arsc[poff+20:poff+20+csz]
        ui = cfg[35] if csz >= 36 else 0
        dens = struct.unpack_from('<H', cfg, 14)[0]
        eidx_off = poff + 20 + csz
        live = 0
        print('--- chunk@%#x uiMode=%02x density=%d' % (poff, ui, dens))
        for i in range(ec):
            eoff = struct.unpack_from('<I', arsc, eidx_off + 4*i)[0]
            if eoff == 0xFFFFFFFF: continue
            ep = poff + es + eoff
            if ep + 20 > pkg_end: continue
            esz, fl, k = struct.unpack_from('<HHI', arsc, ep)
            vt = arsc[ep+11]
            vd = struct.unpack_from('<I', arsc, ep+12)[0]
            val = gstr(vd) if vt == 3 else ('t%d:0x%x' % (vt, vd))
            print('    key %d (%s) -> %s' % (k, kstr(k), val))
            live += 1
        print('    live entries:', live)
    poff += sz3
print('walk complete')
