#!/usr/bin/env python3
"""
build_night_overlay.py — CI build script
Creates a night-mode-enabled repackaged RRO overlay APK from a stock
PUIThemeKeqingClock.apk, then packages a Magisk/Kitsune module.

ResTable_type layout used here (aapt2, extended header):
  +0  type u16 (0x0201)
  +2  headerSize u16  (= 20 + configSize, i.e. config embedded in header)
  +4  size u32 (whole chunk)
  +8  id u8 (type id)
  +9  res0 u8
  +10 res1 u16 (pad)
  +12 entryCount u32
  +16 entriesStart u32 (offset from chunk start to entries blob)
  +20 config (ResTable_config, configSize bytes; 28 in this overlay: density only)
  +20+configSize  entry offset array (entryCount * 4)
  +entriesStart   entries blob

Our night chunk: clone the drawable chunk, extend config 28 -> 36 bytes
(uiMode = NIGHT_YES 0x02), keep only the 12 icon entries, append before package end.
"""
import zipfile, struct, os, sys

SRC_APK = sys.argv[1] if len(sys.argv) > 1 else 'stock/PUIThemeKeqingClock.apk'
OUT_DIR = 'out'
OLD_PKG = 'com.coloros.alarmclock.PUIThemeKeqingClock'
NEW_PKG = 'com.coloros.alarmclock.PuiThemeKeqingNight'   # equal length (42 chars)

os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------- arsc helpers
def find_pkg(arsc):
    off = 12
    t, hs, sz = struct.unpack_from('<HHI', arsc, off)
    off += sz
    t2, hs2, sz2 = struct.unpack_from('<HHI', arsc, off)
    assert t2 == 0x0200, 'package chunk not found'
    return off, hs2, sz2

def locate_drawable_chunk(arsc, pkg_off, hs2, pkg_end, key_lo=2, key_hi=13):
    """Find drawable ResTable_type chunk (tid=3) containing >=10 of our icon entries."""
    poff = pkg_off + hs2
    while poff + 8 <= pkg_end:
        t3, hs3, sz3 = struct.unpack_from('<HHI', arsc, poff)
        if poff + sz3 > pkg_end:
            break
        if t3 == 0x0201 and arsc[poff+8] == 3:
            ec = struct.unpack_from('<I', arsc, poff+12)[0]
            es = struct.unpack_from('<I', arsc, poff+16)[0]
            cfg_size = struct.unpack_from('<I', arsc, poff+20)[0]
            eidx_off = poff + 20 + cfg_size
            if eidx_off + ec*4 <= pkg_end:
                hit = 0
                for i in range(ec):
                    eoff = struct.unpack_from('<I', arsc, eidx_off + 4*i)[0]
                    if eoff == 0xFFFFFFFF: continue
                    ep = poff + es + eoff
                    if ep + 8 > pkg_end: continue
                    _, _, k = struct.unpack_from('<HHI', arsc, ep)
                    if key_lo <= k <= key_hi:
                        hit += 1
                if hit >= 10:
                    return poff, hs3, sz3, ec, es, cfg_size
        poff += sz3
    raise RuntimeError('drawable chunk with icon entries not found')

def build_night_arsc(arsc):
    pkg_off, hs2, sz2 = find_pkg(arsc)
    pkg_end = pkg_off + sz2
    poff, hs3, sz3, ec, es, cfg_size = locate_drawable_chunk(arsc, pkg_off, hs2, pkg_end)
    print(f'[arsc] source drawable chunk @{poff:#x} hs={hs3} size={sz3} entries={ec} cfgSize={cfg_size}')

    OURS = set(range(2, 14))
    cfg_old = bytes(arsc[poff+20:poff+20+cfg_size])
    assert struct.unpack_from('<I', cfg_old, 0)[0] == cfg_size

    new_cfg = bytearray(36)
    new_cfg[0:len(cfg_old)] = cfg_old
    struct.pack_into('<I', new_cfg, 0, 36)
    new_cfg[35] = 0x02                # UI_MODE_NIGHT_YES
    new_hs = 20 + 36                  # 56 (config embedded, no extra pad; offsets stay 4-aligned)

    eidx_src = bytearray(arsc[poff+20+cfg_size:poff+20+cfg_size+ec*4])
    ent_src = bytearray(arsc[poff+es:poff+sz3])
    # entries are keyed: entry index != key index. Null entries whose KEY is not
    # one of our 12 icons (keys 2..13), by inspecting each entry's key field.
    # NOTE: ent_src already starts at entriesStart, so entry position = eoff directly.
    eidx = bytearray(eidx_src)
    for i in range(ec):
        eoff = struct.unpack_from('<I', eidx, 4*i)[0]
        if eoff == 0xFFFFFFFF:
            continue
        ep = eoff
        if ep + 8 > len(ent_src):
            struct.pack_into('<I', eidx, 4*i, 0xFFFFFFFF)
            continue
        _, _, k = struct.unpack_from('<HHI', ent_src, ep)
        if k not in OURS:
            struct.pack_into('<I', eidx, 4*i, 0xFFFFFFFF)
    ent_area = ent_src
    new_es = new_hs + ec*4

    chunk = bytearray()
    chunk += struct.pack('<HH', 0x0201, new_hs)
    chunk += struct.pack('<I', 0)                      # size placeholder
    chunk += bytes([arsc[poff+8], arsc[poff+9], 0, 0]) # id, res0, res1(2)
    chunk += struct.pack('<II', ec, new_es)
    chunk += new_cfg
    chunk += eidx
    chunk += ent_area
    struct.pack_into('<I', chunk, 4, len(chunk))

    out = bytearray(arsc[:pkg_end]) + bytearray(chunk) + bytearray(arsc[pkg_end:])
    new_pkg = sz2 + len(chunk)
    struct.pack_into('<I', out, pkg_off+4, new_pkg)
    tbl = struct.unpack_from('<I', out, 4)[0]
    struct.pack_into('<I', out, 4, tbl + len(chunk))
    print(f'[arsc] night chunk {len(chunk)}B injected; pkg {sz2}->{new_pkg}, table {tbl}->{tbl+len(chunk)}')
    return bytes(out)

# ---------------------------------------------------------------- apk rename
def rename_pkg(member_data: bytes) -> bytes:
    o16 = OLD_PKG.encode('utf-16-le')
    n16 = NEW_PKG.encode('utf-16-le')
    assert len(o16) == len(n16)
    return member_data.replace(o16, n16)

# ---------------------------------------------------------------- main
def main():
    assert len(OLD_PKG) == len(NEW_PKG)
    zin = zipfile.ZipFile(SRC_APK)
    members = []
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename in ('AndroidManifest.xml', 'resources.arsc'):
            data = rename_pkg(data)
            print(f'[rename] {item.filename} patched')
        if item.filename == 'resources.arsc':
            data = build_night_arsc(bytearray(data))
        members.append((item, data))

    unsigned = os.path.join(OUT_DIR, 'overlay_night_unsigned.apk')
    zout = zipfile.ZipFile(unsigned, 'w', zipfile.ZIP_DEFLATED)
    for item, data in members:
        comp = zipfile.ZIP_STORED if item.compress_type == 0 else zipfile.ZIP_DEFLATED
        zout.writestr(item, data, compress_type=comp)
    zout.close()
    print(f'[build] unsigned overlay: {unsigned} ({os.path.getsize(unsigned)} B)')

    # sanity: reopen and verify night chunk + rename
    z = zipfile.ZipFile(unsigned)
    arsc = z.read('resources.arsc')
    pkg_off, hs2, sz2 = find_pkg(arsc)
    pkg_end = pkg_off + sz2
    poff = pkg_off + hs2
    night = False
    while poff + 8 <= pkg_end:
        t3, hs3, sz3 = struct.unpack_from('<HHI', arsc, poff)
        if poff + sz3 > pkg_end: break
        if t3 == 0x0201 and arsc[poff+8] == 3:
            cs = struct.unpack_from('<I', arsc, poff+20)[0]
            if cs >= 36 and arsc[poff+20+35] == 0x02:
                night = True
        poff += sz3
    assert night, 'night chunk missing after build!'
    print('[verify] night chunk present OK')
    mf = z.read('AndroidManifest.xml')
    assert OLD_PKG.encode('utf-16-le') not in mf
    assert NEW_PKG.encode('utf-16-le') in mf
    print('[verify] package renamed OK')

if __name__ == '__main__':
    main()
