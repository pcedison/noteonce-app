#!/bin/bash
set -e
src="$(cd "$(dirname "$0")/.." && pwd)/Start-Mac.command"
tmp="$(mktemp -d /tmp/NoteOnce-R1-Launcher-XXXXXX)"
cd "$tmp"
mkdir -p bin '甲 乙 & package'
project="$tmp/甲 乙 & package"
cp "$src" "$project/"
cp -R "$(dirname "$src")"/{index.js,package.json,package-lock.json,src,source} "$project/"
export TESTTMP="$tmp"
cat > bin/expo <<'MOCK'
#!/bin/bash
echo "expo $*" >> "$TESTTMP/calls"
case "$1" in
whoami) if test -e "$TESTTMP/signed";then echo "test-user";exit 0;fi;echo "Not logged in";exit 1;;
login) [ "$2" = --browser ] || exit 1;touch "$TESTTMP/signed";;
start) [ "$*" = 'start --go --lan --port 8095' ] || exit 1;;
*) exit 1;;
esac
MOCK
cat > bin/npm <<'MOCK'
#!/bin/bash
echo "npm $*" >> "$TESTTMP/calls"
[ "$*" = 'ci --ignore-scripts --no-audit --no-fund --include=dev' ] || exit 1
[ ! -e "$TESTTMP/no-network" ] || exit 1
mkdir -p node_modules/.bin
cp "$TESTTMP/bin/expo" node_modules/.bin/
MOCK
chmod 755 bin/npm bin/expo
export PATH="$tmp/bin:$PATH"
run="$project/Start-Mac.command"
printf '\n' | "$run" > output
grep -q 'test-user' output; grep -q 'expo login --browser' calls
echo 'PASS First install and browser login'
bash "$run" > output
grep -q '套件與上次相同' output
[ "$(grep -c '^npm ci' calls)" -eq 1 ]
[ "$(grep -c '^expo start --go --lan --port 8095' calls)" -eq 2 ]
echo 'PASS Fast path after install, directories with spaces, Chinese and &'
echo '  ' >> "$project/package-lock.json"
mv signed unsigned
echo A | "$run" > output
grep -q '略過登入' output
[ "$(grep -c '^npm ci' calls)" -eq 2 ]
[ "$(grep -c '^expo login' calls)" -eq 1 ]
echo 'PASS Lockfile invalidates cache, Android only skips login'
touch no-network
echo '  ' >> "$project/package.json"
if "$run" >output 2>&1;then exit 1;fi
grep -q '安裝未完成' output
echo 'PASS Refuses start after npm failure'
mv "$project/package-lock.json" tmp.lock
if "$run" >output 2>&1;then exit 1;fi
grep -q '找不到完整專案' output
echo 'PASS Missing lockfile refused'
[ "$(grep -c '^expo start --go --lan --port 8095' calls)" -eq 3 ]
mv tmp.lock "$project/package-lock.json"
echo ' ' >> "$project/source/trial.html"
if "$run" >output 2>&1;then exit 1;fi
grep -q '內嵌內容不一致' output
echo 'PASS Mismatched embedded page refuses start'
echo "Done"
