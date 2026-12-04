"""Build the NO-ROOT runtime overlay APK variant.

Difference from the Magisk module variant:
  - This APK is INSTALLED as a normal user app via `adb install` (or even
    "install from storage" on some ROMs). It must carry, in its binary
    AndroidManifest, the RRO overlay markers:
        <overlay android:targetPackage="com.coloros.alarmclock"
                 android:targetName="..." (optional)
                 android:isStatic="false"
                 android:priority="...">
  - The stock overlay's manifest already HAS these markers (it is itself an RRO
    targeting com.coloros.alarmclock). We simply reuse its manifest bytes:
      * patch the internal `package=` attribute (rename, equal-length)
      * leave <overlay> attributes untouched (same targetPackage, non-static)
  - resources.arsc gets the same night-chunk surgery as the module variant.

Enabling after install (no root needed, adb only):
    adb shell cmd overlay enable --user current com.coloros.alarmclock.PuiThemeKeqingNight
    (disable: adb shell cmd overlay disable --user current ...)

Signature note: user-installed RROs are signature-checked only against
themselves (no prior install), so a self-signed key is fine as long as the
platform does not restrict overlay installation by allowlist.
"""
import zipfile, struct, os, sys

SRC_APK = sys.argv[1] if len(sys.argv) > 1 else 'stock/PUIThemeKeqingClock.apk'
OUT_DIR = 'out'
OLD_PKG = 'com.coloros.alarmclock.PUIThemeKeqingClock'
NEW_PKG = 'com.coloros.alarmclock.PuiThemeKeqingNight'
assert len(OLD_PKG) == len(NEW_PKG)
os.makedirs(OUT_DIR, exist_ok=True)

# Reuse the exact arsc surgery from the module builder.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_night_overlay import (find_pkg, build_night_arsc, rename_pkg,
                                 locate_drawable_chunk)  # noqa: E402

def main():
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

    unsigned = os.path.join(OUT_DIR, 'overlay_night_runtime_unsigned.apk')
    zout = zipfile.ZipFile(unsigned, 'w', zipfile.ZIP_DEFLATED)
    for item, data in members:
        comp = zipfile.ZIP_STORED if item.compress_type == 0 else zipfile.ZIP_DEFLATED
        zout.writestr(item, data, compress_type=comp)
    zout.close()
    print(f'[build] runtime overlay (unsigned): {unsigned} ({os.path.getsize(unsigned)} B)')

    # sanity: manifest must still contain an <overlay> tag marker; in binary AXML
    # the overlay attrs are encoded, so check for the targetPackage string.
    z = zipfile.ZipFile(unsigned)
    mf = z.read('AndroidManifest.xml')
    tp = 'com.coloros.alarmclock'.encode('utf-16-le')
    assert tp in mf, 'targetPackage missing from manifest!'
    print('[verify] manifest targets com.coloros.alarmclock OK')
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
    assert night, 'night chunk missing'
    print('[verify] night chunk present OK')

if __name__ == '__main__':
    main()
