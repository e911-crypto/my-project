"""Хранилище проекта в облаках по WebDAV: Облако Mail.ru (CLOUD=mailru, по умолчанию) и Яндекс Диск (CLOUD=yandex)
вместо хранения больших файлов в GitHub / Git LFS (указание заказчика 20.12.2026).

Доступ: пароли приложений (Mail.ru — «Полный доступ к Облаку, WebDAV»; Яндекс — «Файлы») сохранены в настройках облачной
среды (Network secrets → webdav.cloud.mail.ru / webdav.yandex.ru, логин и пароль). Прокси подставляет его в запросы; здесь — заглушка dummy:dummy.
Пароль в коде, в переменных окружения и в чате не хранить.

  python3 tools/storage/mailru_webdav.py check                      — доступ к Облаку (PROPFIND корня)
  python3 tools/storage/mailru_webdav.py push <файлы или папки>     — выгрузить, сверить размер, записать в манифест
  python3 tools/storage/mailru_webdav.py pull [маска]               — скачать по манифесту, сверить sha256
      EXT_DIR=$S python3 … pull _full_models/truck/                  — полные модели в $S/show/, $S/engine9/ (новая сессия)
  python3 tools/storage/mailru_webdav.py verify                     — сверить размеры в Облаке с манифестом
  python3 tools/storage/mailru_webdav.py push-ext <папка> <файлы>   — файлы вне репозитория (полные модели) в <папка>/

Манифест: tools/storage/mailru_manifest.json — путь в репозитории → {size, sha256, remote}. Он хранится в git;
сами файлы после успешной выгрузки и сверки убираются из git (git rm --cached + .gitignore) — отдельным шагом.
"""
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOSTS = {"mailru": "https://webdav.cloud.mail.ru",      # Облако Mail.ru — основное хранилище
         "yandex": "https://webdav.yandex.ru"}           # Яндекс Диск — вторая копия / запасное место (20.12.2026)
CLOUD = os.environ.get("CLOUD", "mailru")
HOST = HOSTS[CLOUD]
BASE = "/my-project"                               # папка проекта в облаке
MANIFEST = os.path.join(ROOT, "tools", "storage", "%s_manifest.json" % CLOUD)
AUTH = ["-u", "dummy:dummy"]                       # прокси заменяет на сохранённый пароль приложения


YA_API = "https://cloud-api.yandex.net/v1/disk"
YA_AUTH = ["-H", "Authorization: OAuth dummy"]          # прокси подставляет сохранённый OAuth-токен для cloud-api.yandex.net


def ya_get(sub, path, params=""):
    q = "path=" + urllib.parse.quote("disk:" + BASE + "/" + path.replace(os.sep, "/")) + params
    r = subprocess.run(["curl", "-sS", "--max-time", "120"] + YA_AUTH + ["-w", "\n%{http_code}", "%s/resources%s?%s" % (YA_API, sub, q)],
                       capture_output=True, text=True)
    body, _, code = r.stdout.rpartition("\n")
    try:
        return int(code), json.loads(body) if body.strip() else {}
    except ValueError:
        return int(code or 0), {"raw": body[:300]}


def ya_mkdirs(rel_dir):
    parts = [p for p in rel_dir.replace(os.sep, "/").split("/") if p]
    for i in range(0, len(parts) + 1):
        sub = "/".join(parts[:i])
        q = "path=" + urllib.parse.quote("disk:" + BASE + ("/" + sub if sub else ""))
        subprocess.run(["curl", "-sS", "-o", "/dev/null", "--max-time", "60", "-X", "PUT"] + YA_AUTH + ["%s/resources?%s" % (YA_API, q)])


def ya_put(f, rel):
    code, j = ya_get("/upload", rel, "&overwrite=true")
    if code != 200 or "href" not in j:
        return False, "ссылка на загрузку: %s %s" % (code, j)
    r = subprocess.run(["curl", "-sS", "--retry", "3", "--max-time", "3600", "-T", f, "-o", "/dev/null", "-w", "%{http_code}", j["href"]],
                       capture_output=True, text=True)
    return r.stdout in ("201", "202"), "загрузка: %s %s" % (r.stdout, r.stderr.strip()[:200])


def ya_meta(rel):
    code, j = ya_get("", rel, "&fields=size,sha256")
    return (j.get("size", -1), j.get("sha256")) if code == 200 else (-1, None)


def curl(*args, out=None):
    cmd = ["curl", "-sS", "--retry", "3", "--max-time", "3600"] + AUTH + list(args)
    if out:
        cmd += ["-o", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def url(rel):
    return HOST + urllib.parse.quote(BASE + "/" + rel.replace(os.sep, "/"))


def status(method, rel, extra=()):
    rc, out, err = curl("-X", method, "-o", "/dev/null", "-w", "%{http_code}", *extra, url(rel))
    return int(out or 0) if rc == 0 else -1


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load():
    return json.load(open(MANIFEST)) if os.path.exists(MANIFEST) else {}


def save(m):
    json.dump(m, open(MANIFEST, "w"), ensure_ascii=False, indent=1, sort_keys=True)


def mkdirs(rel_dir):
    parts = [p for p in rel_dir.replace(os.sep, "/").split("/") if p]
    status("MKCOL", "")
    for i in range(1, len(parts) + 1):
        status("MKCOL", "/".join(parts[:i]))


def remote_size(rel):
    rc, out, err = curl("-I", url(rel))
    for line in out.splitlines():
        if line.lower().startswith("content-length:"):
            return int(line.split(":")[1])
    return -1


SKIP = (".git", os.path.join("game", ".godot"))          # служебная папка git и кэш Godot (пересоздаётся) — не выгружаются
SKIP_FILES = {os.path.join("tools", "storage", c + "_manifest.json") for c in ("mailru", "yandex")}   # меняются во время выгрузки — в git


_LOCK = threading.Lock()
_MADE = set()                                             # папки, уже созданные в Облаке за этот запуск
PAR = int(os.environ.get("PAR", "6"))                     # параллельных выгрузок (мелкие файлы упираются в число запросов, не в канал)


def _mkdirs_once(rel_dir):
    with _LOCK:                                           # папку создаёт один поток, остальные ждут её
        if rel_dir in _MADE:
            return
        (ya_mkdirs if CLOUD == "yandex" else mkdirs)(rel_dir)
        d = rel_dir
        while True:
            _MADE.add(d)
            if not d:
                break
            d = os.path.dirname(d)


def _push_one(f, rel, size, h):
    err, out, rs, ok = "", "", -1, False
    for wait in (0, 10, 30, 60, 120, 300):                # временные отказы сервиса (503 и т. п.) — повтор с паузой
        if wait:
            print("  повтор через %d с: %s %s" % (wait, rel, err.strip()[:120]), flush=True)
            time.sleep(wait)
        _mkdirs_once(os.path.dirname(rel))
        if CLOUD == "yandex":                             # REST API: размер и sha256 сверяются по ответу Диска
            ok, err = ya_put(f, rel)
            rs, rh = ya_meta(rel)
            ok = ok and rs == size and rh == h
            out = "API"
        elif size > CHUNK:                                # Облако Mail.ru не принимает по WebDAV длинную загрузку (show.blend 1,37 ГБ и кусок 900 МБ
            ok, out, err, rs = _push_parts(f, rel, size, h)  # 20.12.2026: тело ушло, ответа нет) — кусками по CHUNK, сборка при pull
        else:
            rc, out, err = curl("-Y", "1000", "-y", "120", "-T", f, "-o", "/dev/null", "-w", "%{http_code}", url(rel))
            rs = remote_size(rel)
            ok = rc == 0 and out in ("200", "201", "204") and rs == size
        if ok:
            break
    print("%s %s  %.1f МБ  код %s  в Облаке %d байт" % ("OK " if ok else "ОШИБКА", rel, size / 1e6, out, rs), flush=True)
    return ok, err


CHUNK = int(float(os.environ.get("MAILRU_CHUNK_MB", "200")) * 1e6)


def part_names(rel, size, h):
    """Имя куска содержит начало sha256 всего файла: у каждой версии свои куски. 22.12.2026: имена были без версии, а кусок с тем же
    размером (200 МБ) не выгружался повторно — у show.blend и show_oper.blend в Облаке остался первый кусок прежней версии."""
    return ["%s.%s.part%03d" % (rel, h[:8], i) for i in range((size + CHUNK - 1) // CHUNK)]


def _drop_old(old, new):
    """Удалить из Облака куски и целый файл прежней версии этого же файла — после сверки новой (раньше копились: 1,36 ГБ дублей)."""
    keep = set(new.get("parts") or [])
    names = list(old.get("parts") or [])
    if new.get("parts") and old.get("remote"):            # новая версия — кусками, целый файл с тем же именем — прежняя версия
        names.append(old["remote"][len(BASE) + 1:])
    for nm in names:
        if nm not in keep and remote_size(nm) >= 0:
            print("  прежняя версия удалена: %s  код %s" % (nm, curl("-X", "DELETE", "-o", "/dev/null", "-w", "%{http_code}", url(nm))[1]), flush=True)


def _push_parts(f, rel, size, h):
    """Файл > CHUNK — кусками <rel>.<sha256[:8]>.partNNN (временный кусок пишется рядом в TMPDIR и удаляется)."""
    import tempfile
    names = part_names(rel, size, h)
    with open(f, "rb") as src:
        for i, nm in enumerate(names):
            n = min(CHUNK, size - i * CHUNK)
            fd, tmp = tempfile.mkstemp(prefix="chunk_")
            try:
                with os.fdopen(fd, "wb") as dst:
                    left = n
                    while left:
                        b = src.read(min(left, 1 << 22))
                        dst.write(b)
                        left -= len(b)
                if remote_size(nm) != n:
                    rc, out, err = curl("-Y", "1000", "-y", "120", "-T", tmp, "-o", "/dev/null", "-w", "%{http_code}", url(nm))
                    if rc != 0 or out not in ("200", "201", "204") or remote_size(nm) != n:
                        return False, out, "кусок %s: код %s %s" % (nm, out, err), -1
                print("  кусок %s  %.1f МБ" % (nm, n / 1e6), flush=True)
            finally:
                os.remove(tmp)
    return True, "201×%d" % len(names), "", sum(remote_size(nm) for nm in names)


def push(paths, ext_prefix=None):
    """ext_prefix: файлы вне репозитория (полные модели из рабочей папки) кладутся в Облако под <ext_prefix>/<имя>.
    Файл, записанный в манифест с той же sha256, пропускается без запроса к Облаку (наличие в Облаке сверяет verify)."""
    from concurrent.futures import ThreadPoolExecutor
    m = load()
    files = []
    for p in paths:
        p = os.path.abspath(p)
        if os.path.isdir(p):
            for d, dirs, fs in os.walk(p):
                dirs[:] = [x for x in dirs if os.path.relpath(os.path.join(d, x), ROOT) not in SKIP and x != "__pycache__"]
                files += [os.path.join(d, f) for f in fs if os.path.relpath(os.path.join(d, f), ROOT) not in SKIP_FILES]
        else:
            files.append(p)
    todo = []
    for f in sorted(files):
        rel = os.path.relpath(f, ROOT) if ext_prefix is None else ext_prefix + "/" + os.path.basename(f)
        size, h = os.path.getsize(f), sha256(f)
        if m.get(rel, {}).get("sha256") == h:
            continue
        todo.append((f, rel, size, h))
    print("к выгрузке: %d файлов, %.2f ГБ (уже в манифесте: %d)" % (len(todo), sum(t[2] for t in todo) / 1e9, len(files) - len(todo)), flush=True)
    failed = []

    def job(t):
        f, rel, size, h = t
        ok, err = _push_one(f, rel, size, h)
        old = m.get(rel, {})
        with _LOCK:
            if ok:
                m[rel] = {"size": size, "sha256": h, "remote": BASE + "/" + rel.replace(os.sep, "/")}
                if CLOUD != "yandex" and size > CHUNK:
                    m[rel]["parts"] = part_names(rel, size, h)
                if ext_prefix is not None:
                    m[rel]["local"] = f
                save(m)
            else:
                failed.append((rel, err.strip()[:200]))
        if ok and old and CLOUD != "yandex":
            _drop_old(old, m[rel])
    with ThreadPoolExecutor(max_workers=max(1, PAR)) as ex:
        list(ex.map(job, todo))
    if failed:
        sys.exit("не выгружено %d файлов, первый: %s" % (len(failed), failed[0]))


def pull(mask=""):
    m = load()
    for rel, e in sorted(m.items()):
        if mask and mask not in rel:
            continue
        dst = e.get("local") or os.path.join(ROOT, rel)
        if e.get("local") and os.environ.get("EXT_DIR"):    # новый аккаунт / новая сессия: своя папка черновиков
            dst = os.path.join(os.environ["EXT_DIR"], os.path.basename(os.path.dirname(e["local"])), os.path.basename(e["local"]))
        if os.path.exists(dst) and sha256(dst) == e["sha256"]:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if CLOUD == "yandex":
            code, j = ya_get("/download", rel)
            r = subprocess.run(["curl", "-sS", "-L", "--retry", "3", "--max-time", "3600", "-o", dst + ".part", j.get("href", "")],
                               capture_output=True, text=True)
            rc = r.returncode if code == 200 else 1
        elif e.get("parts"):                              # собрать из кусков
            rc = 0
            with open(dst + ".part", "wb") as o:
                for nm in e["parts"]:
                    r_, out, err = curl(url(nm), out=dst + ".chunk")
                    rc = rc or r_
                    with open(dst + ".chunk", "rb") as c:
                        for b in iter(lambda: c.read(1 << 22), b""):
                            o.write(b)
            if os.path.exists(dst + ".chunk"):
                os.remove(dst + ".chunk")
        else:
            rc, out, err = curl(url(rel), out=dst + ".part")
        if rc != 0 or sha256(dst + ".part") != e["sha256"]:
            sys.exit("скачивание не сверилось: %s" % rel)
        os.replace(dst + ".part", dst)
        print("OK", rel)


def verify():
    bad = 0
    for rel, e in sorted(load().items()):
        rs = ya_meta(rel)[0] if CLOUD == "yandex" else (sum(remote_size(nm) for nm in e["parts"]) if e.get("parts") else remote_size(rel))
        if rs != e["size"]:
            bad += 1
            print("НЕ СОВПАДАЕТ", rel, rs, e["size"])
    print("файлов в манифесте %d, расхождений %d" % (len(load()), bad))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "check" and CLOUD == "yandex":
        code, j = subprocess.run(["curl", "-sS", "-w", "\n%{http_code}"] + YA_AUTH + [YA_API], capture_output=True, text=True).stdout.rpartition("\n")[2], None
        print("Яндекс Диск API:", code, "(200 — доступ есть; 401 — токен не подставлен или неверен)")
    elif cmd == "check":
        code = status("PROPFIND", "", ("-H", "Depth: 0"))
        print("PROPFIND корня:", code, "(207 — доступ есть; 401/403 — пароль не подставлен или неверен)")
    elif cmd == "push":
        push(sys.argv[2:])
    elif cmd == "push-ext":                                   # push-ext <папка в Облаке> <файлы>
        push(sys.argv[3:], ext_prefix=sys.argv[2])
    elif cmd == "pull":
        pull(sys.argv[2] if len(sys.argv) > 2 else "")
    elif cmd == "push-raw":                                   # push-raw <папка в Облаке> <файлы> — без записи в манифест
        for f in sys.argv[3:]:                                # (сами манифесты: иначе файл меняется во время своей выгрузки)
            ok, err = _push_one(f, sys.argv[2] + "/" + os.path.basename(f), os.path.getsize(f), sha256(f))
            if not ok:
                sys.exit("не выгружен %s: %s" % (f, err.strip()[:200]))
    elif cmd == "verify":
        verify()
