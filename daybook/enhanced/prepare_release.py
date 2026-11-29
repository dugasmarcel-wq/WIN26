"""Apply Enhanced-only updater, identity, version and signed-test integration.
Run AFTER prepare.py, prepare_frontend.py and prepare_native.py on a clean checkout.
"""
import json
import re
import sys
from pathlib import Path

root = Path(sys.argv[1])
channel = sys.argv[2]
config = json.loads((root / "enhanced/release-version.json").read_text())
version = config["versionCode"]
name = config["versionName"]
assert channel in ("existing", "permanent")
assert type(version) is int and 15 < version <= 2100000000
assert isinstance(name, str) and re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", name)
oldpkg = "com.marcel.daybookenhanced"
pkg = oldpkg if channel == "existing" else oldpkg + ".permanent"
prefix = "daybook-enhanced-" + channel
base = "https://github.com/dugasmarcel-wq/WIN26/releases/download/"
src = root / "src/com/marcel/daybook"
def change(p, old, new):
    s = p.read_text()
    if s.count(old) != 1:
        raise RuntimeError(f"Unexpected source {p}: {old[:100]}")
    p.write_text(s.replace(old, new, 1))

manifest = root / "AndroidManifest.xml"
change(manifest, 'android:versionCode="15" android:versionName="1.14"',
       f'android:versionCode="{version}" android:versionName="{name}"')
change(manifest, '  <uses-permission android:name="android.permission.INTERNET"/>',
       '  <uses-permission android:name="android.permission.INTERNET"/>\n'
       '  <uses-permission android:name="android.permission.REQUEST_INSTALL_PACKAGES"/>')
if channel == "permanent":
    # Distinct application and provider authority: never uninstall the 1.14 app.
    change(manifest, '<application android:label="Daybook Enhanced"', '<application android:label="Daybook Enhanced Permanent"')

main = src / "Main.java"
change(main, "BackupStore.request(this);BackupStore.schedule(this);",
       "BackupStore.request(this);BackupStore.schedule(this);updates.onResume();")
change(main, 'case "check":tell("This separate build has no automatic update channel.");break;',
       'case "check":runOnUiThread(()->updates.check(true));break;')
updates = src / "Updates.java"
change(updates, 'static final String BASE="https://github.com/dugasmarcel-wq/WIN26/releases/download/win26-update-100141/";',
       f'static final String BASE="{base}";\n    static final String CHANNEL="{prefix}";')
change(updates, 'fetch(BASE+"daybook-update.json",out,16384);',
       'fetch(BASE+CHANNEL+"-channel/daybook-enhanced-update.json",out,16384);')
change(updates, 'long version=m.getLong("versionCode");',
       'long version=m.getLong("versionCode");\n'
       '                if(!a.getPackageName().equals(m.getString("packageName")) || version<=0 || version>2100000000L)'
       'throw new IOException("Unexpected update package or version.");')
change(updates, 'BASE+"Daybook-"+version+".apk"',
       'BASE+CHANNEL+"-v"+version+"/Daybook-Enhanced-"+version+".apk"')
change(updates, 'if(apk==null||!a.getPackageName().equals(apk.packageName)',
       'if(apk==null||apk.signingInfo==null||own.signingInfo==null||!a.getPackageName().equals(apk.packageName)')
change(updates, 'setTitle("Update Daybook to "', 'setTitle("Update Daybook Enhanced to "')
change(updates, 'a.tell("Daybook is up to date.")','a.tell("Daybook Enhanced is up to date.")')
# Keep existing UI, with one unobtrusive Settings row.
js = root / "assets/enhanced.js"
change(js, "     setting('Method of 4 targets'",
       "     setting('App updates','Daybook Enhanced '+esc(state.version),'Check now','enhancedUpdate')+\n"
       "     setting('Method of 4 targets'")
change(js, "   $('#editTargets').onclick=", "   $('#enhancedUpdate').onclick=()=>api('check');\n   $('#editTargets').onclick=")

# Test the exact release-signed app, not a second APK signed with an unrelated test key.
smoke = root / "test/EnhancedSmoke.java"
change(smoke, "    Main activity;", "    Main activity; Bundle options;")
change(smoke, "super.onCreate(args);start();", "super.onCreate(args);options=args;start();")
change(smoke, '            String id="four-spiritual";',
       '''            String id="four-spiritual";
            String probe=options==null?"":options.getString("probe","");
            if(probe.equals("seed")){
                db.saveNote("upgrade-fixture","daily","Upgrade fixture","Retain this across Android updates");
                Investment.log(db,new JSONObject().put("id",id).put("day",today.toString()).put("minutes",17));
                out.putString("stream","UPGRADE_SEEDED");finish(Activity.RESULT_OK,out);return;
            }
            if(probe.equals("verify")){
                check(db.note("upgrade-fixture")!=null,"journal survives in-place upgrade");
                check(goal(db,id,today).getInt("seconds")==1020,"time survives in-place upgrade");
                out.putString("stream","UPGRADE_PRESERVED");finish(Activity.RESULT_OK,out);return;
            }''')
change(smoke, '            out.putString("stream","DAYBOOK_TESTS_PASSED");',
       '''            js("go('settings')");
            expect("!!document.querySelector('#enhancedUpdate')&&!!document.querySelector('#autoNow')","update and backup settings available");
            out.putString("stream","DAYBOOK_TESTS_PASSED");''')
runner = root / "test/run.sh"
s = runner.read_text()
head = s[:s.index("keytool -genkeypair")]
tail = s[s.index("adb shell pm grant"):]
runner.write_text(head + r'''
"$bt/apksigner" sign --ks "$DAYBOOK_KEYSTORE" --ks-key-alias "$DAYBOOK_ALIAS" \
  --ks-pass env:DAYBOOK_STORE_PASSWORD --key-pass env:DAYBOOK_KEY_PASSWORD \
  --out "$out/test.apk" "$out/unsigned.apk"
cp "$DAYBOOK_SIGNED_APK" "$out/app.apk"
"$bt/apksigner" verify --min-sdk-version 28 "$out/test.apk"
cmp "$DAYBOOK_SIGNED_APK" "$out/app.apk"
''')
(root / "test/run_signed.sh").write_text('''#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=build/tests
# This script is for an isolated CI emulator only. Never run it on a personal device.
test "$(adb shell getprop ro.kernel.qemu | tr -d '\\r')" = "1" || test "$(adb shell getprop ro.boot.qemu | tr -d '\\r')" = "1"
adb install -r "$DAYBOOK_PREDECESSOR_APK"
adb install -r "$out/test.apk"
adb shell am instrument -w -e probe seed PKG.test/PKG.EnhancedSmoke | tee "$out/upgrade-seed.txt"
grep -q UPGRADE_SEEDED "$out/upgrade-seed.txt"
adb install -r "$out/app.apk"
adb shell am instrument -w -e probe verify PKG.test/PKG.EnhancedSmoke | tee "$out/upgrade-verify.txt"
grep -q UPGRADE_PRESERVED "$out/upgrade-verify.txt"
# Smoke tests require a clean emulator database.
adb shell pm clear PKG | grep -q Success
''' .replace("PKG", oldpkg) + tail)
# Rewrite ONLY prepared Enhanced package references, leaving backup format untouched.
if pkg != oldpkg:
    for p in [manifest, *src.glob("*.java"), *root.joinpath("test").glob("*"), *root.joinpath("res").rglob("*.xml")]:
        if p.is_file() and p.suffix in (".java", ".xml", ".sh"):
            p.write_text(p.read_text().replace(oldpkg, pkg))
print(f"Prepared {pkg} {name} ({version}) for {prefix}; original backup schema unchanged.")
