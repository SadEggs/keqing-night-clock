#!/usr/bin/env python3
"""
package_module.py — bundle signed overlay APK into a Magisk/Kitsune module zip.

Module design (systemless, zero partition writes):
  - overlay APK stored in module at  overlay/PUIThemeKeqingNight.apk
  - service.sh: waits for boot complete, then bind-mounts the APK over
    /vendor/overlay/PUIThemeKeqingClock.apk (file-to-file bind mount).
    Path is constant; the mounted content is OUR overlay whose internal package
    name differs (no signature clash with any installed package).
  - uninstall / module disable: Magisk automatically unmounts on module removal;
    service.sh also provides manual unmount via `unmount` arg.
"""
import zipfile, os, sys, hashlib

OUT_DIR = 'out'
VERSION = os.environ.get('MODULE_VERSION', '1.0.0')
APK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(OUT_DIR, 'overlay_night_signed.apk')

MODULE_ID = 'keqing_night_clock'
MODZIP = os.path.join(OUT_DIR, f'{MODULE_ID}_v{VERSION}.zip')

service_sh = r'''#!/system/bin/sh
# Keqing Night Clock — systemless overlay mount
# Mounts the night-enabled theme overlay over the stock one.
# Do not modify any partition. Unmount = disable module in Kitsune.

MODDIR=${0%/*}
TARGET=/vendor/overlay/PUIThemeKeqingClock.apk
SRC="$MODDIR/overlay/PUIThemeKeqingNight.apk"

log() { echo "keqing_night_clock: $*" >> /data/local/tmp/keqing_night.log 2>&1; }

case "$1" in
  unmount|umount)
    if grep -qs "$TARGET" /proc/mounts; then
      umount "$TARGET" 2>/dev/null && log "unmounted" || log "umount failed"
    else
      log "not mounted"
    fi
    exit 0
    ;;
esac

# wait for boot to finish (avoid early-mount interference)
while [ "$(getprop sys.boot_completed)" != "1" ]; do
  sleep 2
done
sleep 5

if [ ! -f "$SRC" ]; then
  log "ERROR: overlay APK missing: $SRC"
  exit 1
fi

if grep -qs "$TARGET" /proc/mounts; then
  log "already mounted"
  exit 0
fi

# file-to-file bind mount (no partition write, survives until reboot)
mount -o bind "$SRC" "$TARGET" 2>/dev/null || \
mount --bind "$SRC" "$TARGET" 2>/dev/null

if grep -qs "$TARGET" /proc/mounts; then
  log "mounted OK: $(md5sum "$SRC" | cut -c1-12) over $TARGET"
else
  log "mount FAILED (bind may be unavailable on this kernel)"
fi
'''

module_prop = f'''id={MODULE_ID}
name=Keqing Night Clock (刻晴夜间时钟)
version=v{VERSION}
versionCode={VERSION.replace('.', '')}
author=SadEggs (AI pipeline: GLM-5.3-Flash)
description=Restores Keqing themed clock-widget digits in dark mode. Systemless overlay mount; disable module to revert. AI-generated build pipeline.
updateJson=
'''

# README bundled inside the module zip
MODULE_README = '''# Keqing Night Clock 模块说明

- 原理：systemless bind-mount，把夜间版主题 overlay 覆盖到 /vendor/overlay/PUIThemeKeqingClock.apk
- 不写入任何分区；Kitsune 中停用/删除模块即完全还原
- 安装后需重启一次生效；卸载也需重启
- 日志：/data/local/tmp/keqing_night.log
'''

# Standard Magisk update-binary installer (v2 script API)
UPDATE_BINARY_SH = r'''#!/system/bin/sh
#####################
# Magisk module installer stub
#####################
TMPDIR=/dev/tmp
PERSISTDIR=/sbin/.magisk/mirror
rm -rf $TMPDIR 2>/dev/null
mkdir -p $TMPDIR
cd $TMPDIR
unzip -o "$3" -d $TMPDIR 2>/dev/null

if [ ! -f $TMPDIR/module.prop ]; then
  echo "! module.prop not found"
  exit 1
fi

# env
BOOTMODE=false
[ "$1" = "--boot-mode" ] && BOOTMODE=true

ui_print() { echo "$1"; }
abort() { ui_print "$1"; exit 1; }

ui_print "- Installing Keqing Night Clock v$(grep version= module.prop | cut -d= -f2)"
ui_print "- Extracting module files"

MODDIR=/data/adb/modules/keqing_night_clock
rm -rf $MODDIR
mkdir -p $MODDIR/overlay
cp -f $TMPDIR/module.prop $MODDIR/
cp -f $TMPDIR/service.sh $MODDIR/
cp -f $TMPDIR/README.md $MODDIR/ 2>/dev/null
cp -f $TMPDIR/overlay/PUIThemeKeqingNight.apk $MODDIR/overlay/
chmod 755 $MODDIR/service.sh
chmod 644 $MODDIR/overlay/PUIThemeKeqingNight.apk

ui_print "- Done. Reboot to activate the night overlay."
exit 0
'''

with zipfile.ZipFile(MODZIP, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('module.prop', module_prop)
    z.writestr('service.sh', service_sh)
    z.writestr('README.md', MODULE_README)
    z.writestr('META-INF/com/google/android/update-binary',
               '#!/system/bin/sh\n' + UPDATE_BINARY_SH)
    z.writestr('META-INF/com/google/android/updater-script', '#MAGISK')
    with open(APK, 'rb') as f:
        z.writestr('overlay/PUIThemeKeqingNight.apk', f.read())

print('[module] written:', MODZIP, os.path.getsize(MODZIP), 'bytes')
