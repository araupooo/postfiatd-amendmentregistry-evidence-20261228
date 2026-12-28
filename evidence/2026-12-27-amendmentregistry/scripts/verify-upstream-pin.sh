#!/bin/bash
# Verify a read-only upstream tree matches the pinned commit's file hashes.
# Usage: bash verify-upstream-pin.sh /path/to/upstream
set -eu
UP="${1:?usage: bash verify-upstream-pin.sh /path/to/upstream}"
echo "pinned commit 0085a1ff885d6a446369cf73a4430f75af22be55"
cd "$UP"
sha256sum -c - <<'EOF'
df70bf427cfe58c41794cc95c87713d9ed70bbf185339ae3e8ebf1f496eb92ea  include/xrpl/protocol/Feature.h
c564926fa081d8ef09f65976f66f8e712cecf58ee1c68e0abf58345eea00e772  include/xrpl/protocol/detail/features.macro
01adccf826614b489c1db5b091623c44f4981b4f94a6d404c108522d4bf54b7c  src/libxrpl/protocol/Feature.cpp
346e5b9a04fef7dc248f96e05e239cd7bedbfa8add109a4d20d3a5840220f098  include/xrpl/protocol/digest.h
4029fee9fcfdff0492ab52caebbbcea9c8bd0ece6139913aa3267675054308a5  include/xrpl/protocol/Rules.h
d5028f7c7eadd1a88ad2f90ebe907fcdfedb2114fcdcf885b396fe9cfd616c89  src/libxrpl/protocol/Rules.cpp
EOF
echo "upstream pin OK"
