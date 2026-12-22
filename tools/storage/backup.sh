#!/usr/bin/env bash
# Резервная копия в облака после каждого «коммит и пуш» (указание заказчика 21.12.2026: GitHub может удалить хранилище
# в любой момент). Запускать после git push:  bash tools/storage/backup.sh
#   1) дерево проекта (рабочие файлы, включая LFS-файлы) — в Яндекс Диск и Облако Mail.ru; выгружаются только изменённые (sha256);
#   2) история git — добавочный пакет (git bundle) от последнего выгруженного коммита до HEAD — в оба облака, папка _git/;
#   3) манифесты обоих облаков — в _manifests/ (по ним pull собирает файлы и куски).
# Восстановление без GitHub:  git clone my-project.bundle my-project  (база, Яндекс: _git/my-project.bundle, голова b89064b)
#                             git -C my-project fetch inc_0001_….bundle 'refs/heads/*:refs/heads/*'  — по порядку номеров
# CLOUDS=mailru (или yandex) — только одно облако: цепочка пакетов истории у каждого облака своя, берётся по его манифесту
# (суточный лимит загрузки Яндекса — DiskUploadTrafficLimitExceeded — не должен останавливать копию в Облако).
# Базовый пакет (1,18 ГБ) есть только на Яндекс Диске: в Облаке Mail.ru место делится с почтой (MAILRU_BASE=1 — выгрузить и туда).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
ST=tools/storage/mailru_webdav.py
BR=$(git rev-parse --abbrev-ref HEAD)
DIR=${BUNDLE_DIR:-$HOME/.cache/my-project-bundles}
mkdir -p "$DIR"
BASE_HEAD=b89064bcd254a55a2dfd26b90b6d8c0dd4ad738f        # голова базового пакета _git/my-project.bundle (20.12.2026)
# DIRTY_OK=1 — рабочие файлы правятся параллельно: в дерево уходит их текущий вид, в пакет истории — коммит HEAD
if [ "${DIRTY_OK:-0}" != 1 ] && [ -n "$(git status --porcelain --untracked-files=no -- . ':!tools/storage/*_manifest.json')" ]; then
    echo "есть незакоммиченные изменения в отслеживаемых файлах — сначала коммит и пуш" >&2; exit 1
fi
LAST=$(python3 - <<'EOF'
import json, os, re
m = json.load(open("tools/storage/%s_manifest.json" % (os.environ.get("CLOUDS") or "yandex").split()[0]))
inc = sorted(k for k in m if re.match(r"_git/inc_\d{4}_[0-9a-f]{12}\.bundle$", k))
print(inc[-1] if inc else "")
EOF
)
if [ -n "$LAST" ]; then
    N=$((10#$(sed -E 's/.*inc_([0-9]{4})_.*/\1/' <<< "$LAST")))
    FROM=$(git rev-parse "$(sed -E 's/.*_([0-9a-f]{12})\.bundle$/\1/' <<< "$LAST")")
else
    N=0; FROM=$BASE_HEAD
fi
TO=$(git rev-parse HEAD)
BUNDLES=()
if [ "$FROM" != "$TO" ]; then
    N=$((N + 1))
    F="$DIR/inc_$(printf %04d "$N")_${TO:0:12}.bundle"
    git bundle create "$F" "$FROM..$BR"
    git bundle verify -q "$F"
    BUNDLES+=("$F")
    echo "пакет истории: $(basename "$F")  $(du -h "$F" | cut -f1)  (${FROM:0:7}..${TO:0:7})"
fi
for C in ${CLOUDS:-yandex mailru}; do
    echo "=== $C: дерево проекта"
    CLOUD=$C python3 "$ST" push .
    if [ ${#BUNDLES[@]} -gt 0 ]; then
        echo "=== $C: история git"
        CLOUD=$C python3 "$ST" push-ext _git "${BUNDLES[@]}"
    fi
done
if [ "${MAILRU_BASE:-0}" = 1 ]; then
    CLOUD=mailru python3 "$ST" push-ext _git "$(python3 -c "import json;print(json.load(open('tools/storage/yandex_manifest.json'))['_git/my-project.bundle']['local'])")"
fi
for C in ${CLOUDS:-yandex mailru}; do
    CLOUD=$C python3 "$ST" push-raw _manifests tools/storage/yandex_manifest.json tools/storage/mailru_manifest.json
done
echo "ГОТОВО: ${TO:0:7} в Яндекс Диске и Облаке Mail.ru"
