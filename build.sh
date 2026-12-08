#!/usr/bin/env bash
set -Eeuo pipefail
export LC_ALL=C
HERE=$(cd -- "$(dirname -- "$0")" && pwd)
WORK=${WORK_DIR:-$HERE/work}
OUT=${OUT_DIR:-$HERE/output}
JOBS=${JOBS:-$(nproc)}
BASE_REF=${BASE_REF:-openwrt-24.10-6.6}
AWG_REF=${AWG_REF:-master}
PROFILE=glinet_gl-mt3000
mkdir -p "$WORK" "$OUT"
WORK=$(realpath "$WORK"); OUT=$(realpath "$OUT")
exec > >(tee "$OUT/build.log") 2>&1
trap 'echo "Build failed at line $LINENO; inspect build.log and config/lock files."' ERR
[[ $EUID -ne 0 ]] || { echo 'Run as non-root'; exit 1; }
[[ $(uname -m) == x86_64 ]] || { echo 'Use x86_64 Linux'; exit 1; }
[[ ! -e "$WORK/src" && ! -e "$WORK/awg" && ! -e "$WORK/ssclash" && ! -e "$OUT/firmware" ]] || { echo 'Use a fresh WORK_DIR'; exit 1; }
clone_ref() {
  git init -q "$3"
  git -C "$3" remote add origin "$1"
  git -C "$3" fetch --depth=1 origin "$2"
  git -C "$3" checkout -q --detach FETCH_HEAD
}
clone_ref https://github.com/padavanonly/immortalwrt-mt798x-6.6.git "$BASE_REF" "$WORK/src"
clone_ref https://github.com/2Grey/awg-openwrt.git "$AWG_REF" "$WORK/awg"
clone_ref https://github.com/zerolabnet/SSClash.git refs/tags/v4.7.1 "$WORK/ssclash"
for d in src awg ssclash; do printf '%s %s\n' "$d" "$(git -C "$WORK/$d" rev-parse HEAD)"; done > "$OUT/source-lock.txt"
cd "$WORK/src"
grep -q '^define Device/glinet_gl-mt3000$' target/linux/mediatek/image/filogic.mk
DTS=target/linux/mediatek/dts/mt7981b-glinet-gl-mt3000.dts
# The device has NAND/UBI, never reuse the Huasifei eMMC profile or upgrade code.
grep -q '"glinet,gl-mt3000"' "$DTS"
grep -q '"spi-nand"' "$DTS"
grep -q '"linux,ubi"' "$DTS"
grep -q '&fan {' "$DTS"
python3 "$HERE/prepare-device.py" target/linux/mediatek/image/filogic.mk | tee "$OUT/device-profile.log"
grep -Eq '^KERNEL_PATCHVER[[:space:]]*:?=[[:space:]]*6\.6$' target/linux/mediatek/Makefile
# Fail on upstream version drift rather than silently using another release.
grep -Eq '^PKG_VERSION[[:space:]]*:?=[[:space:]]*4\.7\.1$' "$WORK/ssclash/luci-app-ssclash/Makefile"
grep -Eq '^PKG_VERSION[[:space:]]*:?=[[:space:]]*3\.1\.20261113\.02$' "$WORK/awg/kmod-amneziawg/Makefile"
grep -Eq '^PKG_VERSION[[:space:]]*:?=[[:space:]]*3\.1\.20260812$' "$WORK/awg/amneziawg-tools/Makefile"
grep -Eq '^PKG_VERSION[[:space:]]*:?=[[:space:]]*3\.1\.1$' "$WORK/awg/luci-proto-amneziawg/Makefile"
# Use only the native PadavanOnly recipe; require it to be tracked in the base checkout.
git ls-files --error-unmatch package/luci-app-fancontrol/Makefile >/dev/null
test -f package/luci-app-fancontrol/Makefile
./scripts/feeds update -a
./scripts/feeds install -a
for d in feeds/*; do if [[ -d "$d/.git" ]]; then printf '%s %s\n' "$d" "$(git -C "$d" rev-parse HEAD)"; fi; done >> "$OUT/source-lock.txt"
mkdir -p package/custom
for p in kmod-amneziawg amneziawg-tools luci-proto-amneziawg; do cp -a "$WORK/awg/$p" package/custom/; done
cp -a "$WORK/ssclash/luci-app-ssclash" package/custom/
# Avoid duplicate package definitions from third-party feeds. Remove only feed
# symlinks for explicitly supplied packages and duplicate native Fancontrol; never base files.
for p in kmod-amneziawg amneziawg-tools luci-proto-amneziawg luci-app-ssclash luci-app-fancontrol; do
  for f in package/feeds/*/"$p"; do
    [[ ! -L "$f" ]] || rm -- "$f"
  done
done
# Keep vendor MT7981 driver settings; correct stale target/profile selectors.
python3 "$HERE/configure.py" defconfig/mt7981-ax3000.config "$HERE/packages.txt" .config
cp .config "$OUT/requested.config"
mkdir -p files
cp -a "$HERE/overlay/." files/
chmod 0755 files/etc/uci-defaults/99-mt3000-local files/usr/sbin/mt3000-hw
# Clear the metadata cache created by feeds install before scanning new recipes.
rm -rf tmp
first_rc=0
make defconfig 2>&1 | tee "$OUT/defconfig-first.log" || first_rc=$?
if grep -q 'recursive dependency detected' "$OUT/defconfig-first.log"; then
  cp .config "$OUT/first-resolved.config"
  cp tmp/.packageinfo "$OUT/first-packageinfo.txt"
  python3 "$HERE/resolve-kconfig.py" "$OUT/defconfig-first.log" tmp/.packageinfo .config "$HERE/packages.txt" "$WORK/quarantine" | tee "$OUT/kconfig-quarantine.log"
  cp "$OUT/requested.config" .config
  rm -rf tmp
  make defconfig 2>&1 | tee "$OUT/defconfig.log"
else
  cp "$OUT/defconfig-first.log" "$OUT/defconfig.log"
  [[ $first_rc == 0 ]] || exit "$first_rc"
fi
# Some versions of conf emit errors but exit successfully. Never accept these.
if grep -Ei '(^|[[:space:]:])error:' "$OUT/defconfig.log"; then
  echo 'Kconfig errors remain; refusing compilation'
  exit 1
fi
cp .config "$OUT/resolved.config"
python3 "$HERE/check.py" config .config "$HERE/packages.txt"
cp tmp/.packageinfo "$OUT/resolved-packageinfo.txt"
python3 "$HERE/verify-fan-source.py" tmp/.packageinfo "$OUT/source-lock.txt" "$OUT/fancontrol-source.json"
# Optional configure-only mode for quick diagnostics.
if [[ ${CONFIG_ONLY:-0} == 1 ]]; then exit 0; fi
df -h .
make download -j"$JOBS" V=s
if ! make -j"$JOBS" V=s; then
  echo "Parallel compilation failed; retrying serially for diagnostics"
  make -j1 V=s
fi
DEST=bin/targets/mediatek/filogic
shopt -s nullglob
images=("$DEST"/*glinet_gl-mt3000*sysupgrade.bin)
[[ ${#images[@]} == 1 ]] || { echo 'Expected exactly one GL-MT3000 sysupgrade image'; exit 1; }
# Match exact profile, not a future similarly named device.
[[ $(basename "${images[0]}") == *glinet_gl-mt3000-squashfs-sysupgrade.bin ]] || { echo 'Unexpected image filename'; exit 1; }
manifest=("$DEST"/*glinet_gl-mt3000.manifest)
if [[ ${#manifest[@]} == 0 ]]; then manifest=("$DEST"/*glinet_gl-mt3000*.manifest); fi
if [[ ${#manifest[@]} == 0 ]]; then manifest=("$DEST"/*.manifest); fi
[[ ${#manifest[@]} == 1 ]] || { echo 'No unique manifest'; exit 1; }
cp "${manifest[0]}" "$OUT/candidate.manifest"
# Retain a separately labelled, unverified candidate if final validation fails.
mkdir -p "$OUT/candidate"
cp "${images[0]}" "${manifest[0]}" "$OUT/candidate/"
printf '%s\n' 'UNVERIFIED: do not flash; final validation has not passed.' > "$OUT/candidate/DO-NOT-FLASH.txt"
python3 "$HERE/check.py" manifest "${manifest[0]}" "$HERE/packages.txt" "$OUT/fancontrol-source.json"
# Only expose firmware after package checks, and do not distribute bootloaders.
# Validate actual image metadata and sysupgrade payload before publishing.
staging_dir/host/bin/fwtool -i "$OUT/image-metadata.json" "${images[0]}"
python3 "$HERE/check-image.py" "${images[0]}" "$OUT/image-metadata.json"
mkdir -p "$OUT/firmware"
cp "${images[0]}" "${manifest[0]}" "$OUT/firmware/"
cp "$OUT/fancontrol-source.json" "$OUT/source-lock.txt" "$OUT/resolved.config" "$OUT/image-metadata.json" "$OUT/device-profile.log" "$OUT/firmware/"
cp "$HERE/packages.txt" "$OUT/firmware/requested-packages.txt"
for f in "$DEST"/*glinet_gl-mt3000-initramfs* "$DEST"/profiles.json "$DEST"/version.buildinfo "$DEST"/feeds.buildinfo; do [[ -f $f ]] && cp "$f" "$OUT/firmware/"; done
(cd "$OUT/firmware"; sha256sum -- * > ../SHA256SUMS; mv ../SHA256SUMS .)
rm -rf "$OUT/candidate"
echo 'Firmware compiled and package manifest verified; hardware test still required.'
