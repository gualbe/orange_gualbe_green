# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Gualberto Asencio Cortés
# Part of orange_gualbe_green. See the LICENSE and NOTICE files for details.
"""Peticiones a las fuentes: solo https, solo servidores conocidos y con límites.

Nada se descarga sin que el usuario lo pida. Las direcciones de los ficheros de OpenML las
escribe quien sube el conjunto: por eso no se visita ningún servidor que no esté en la lista,
tampoco al redirigir.
"""
import hashlib
import json
import os
import queue
import threading
import time
from urllib.parse import urljoin, urlsplit

from ...i18n import LocalizedError
from ..cancel import Cancelled, check
from ..store import write_atomic

HOSTS = frozenset((
    "www.openml.org", "openml.org", "api.openml.org", "data.openml.org",
    "raw.githubusercontent.com", "media.githubusercontent.com", "github.com",
    "archive.ics.uci.edu"))
USER_AGENT = "Mozilla/5.0 (compatible; orange3-dataset-client/1.0)"
TIMEOUT = (10, 30)            # segundos para conectar y entre dos bloques de datos
MAX_REDIRECTS = 5
MAX_JSON_MB = 64
RETRIES = 4                   # OpenML responde 429 si se le pide deprisa
UNANSWERED = 2                # intentos con un servidor que no contesta: cada uno son 30 s
DEFAULT_MAX_MB = 200
_CHUNK = 1 << 16


class SourceError(LocalizedError):
    """Una fuente no responde o devuelve algo que no sirve (el mensaje dice qué)."""


class Unreachable(SourceError):
    """No se ha podido preguntar: más tarde puede que sí."""


class Http:
    """Cliente con caché en disco para los metadatos."""

    def __init__(self, cache_dir, session=None):
        self.cache_dir = cache_dir
        self.offline = False         # solo lo que ya está en la caché, aunque sea antiguo
        self._session = session

    @property
    def session(self):
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers["User-Agent"] = USER_AGENT
        return self._session

    def _open(self, url, method="GET", should_stop=None):
        """Respuesta abierta tras seguir las redirecciones una a una."""
        if self.offline:
            raise Unreachable("This has not been downloaded yet.")
        import requests
        wait = 1.0
        for attempt in range(RETRIES):
            check(should_stop)
            retry_after = None
            try:
                target = url
                for _ in range(MAX_REDIRECTS + 1):
                    parts = urlsplit(target)
                    if parts.scheme != "https" or parts.hostname not in HOSTS \
                            or parts.port not in (None, 443):
                        raise SourceError("The address {} is not allowed.", target[:200])
                    answer = self._ask(method, target, should_stop)
                    if answer.status_code not in (301, 302, 303, 307, 308):
                        break
                    target = urljoin(target, answer.headers.get("Location", ""))
                    answer.close()
                else:
                    raise SourceError("Too many redirects.")
                if answer.status_code < 400:
                    return answer
                code, retry_after = answer.status_code, answer.headers.get("Retry-After")
                answer.close()
                if code != 429 and code < 500:
                    raise SourceError("The server answered with error {}.", code)
                problem, last = Unreachable("The server answered with error {}.", code), RETRIES
            except requests.RequestException as e:
                problem = Unreachable("No connection with {}.", urlsplit(url).hostname or "?")
                last = UNANSWERED
                problem.__cause__ = e
            if attempt >= last - 1:
                raise problem
            pause = float(retry_after) if str(retry_after or "").isdigit() else wait
            _sleep(min(pause, 30), should_stop)
            wait *= 3
        raise problem

    def _ask(self, method, url, should_stop):
        """La petición, en otro hilo si se puede parar: esperar a un servidor que no contesta
        no debe impedir parar ni cerrar el widget."""
        def ask():
            return self.session.request(method, url, stream=True, timeout=TIMEOUT,
                                        allow_redirects=False)
        if should_stop is None:
            return ask()
        answers, gone = queue.SimpleQueue(), threading.Event()

        def work():
            try:
                answer = ask()
            except Exception as e:           # noqa: BLE001  (se lanza en el hilo que espera)
                answers.put((None, e))
                return
            answers.put((answer, None))
            if gone.is_set():
                answer.close()

        self.session                         # se crea aquí, no en varios hilos a la vez
        threading.Thread(target=work, daemon=True, name="green-http").start()
        while True:
            try:
                answer, error = answers.get(timeout=.1)
            except queue.Empty:
                if should_stop():
                    gone.set()
                    raise Cancelled() from None
                continue
            if error is not None:
                raise error
            return answer

    def text(self, url, max_age=7 * 86400, should_stop=None, refresh=False):
        """Texto de una dirección de metadatos, guardado en caché ``max_age`` segundos."""
        path = os.path.join(self.cache_dir, "http",
                            hashlib.sha256(url.encode()).hexdigest()[:32] + ".txt")
        if not refresh and os.path.exists(path) and (
                self.offline or time.time() - os.path.getmtime(path) < max_age):
            with open(path, encoding="utf-8") as f:
                return f.read()
        answer = self._open(url, should_stop=should_stop)
        with answer:
            data = b"".join(self._blocks(answer, MAX_JSON_MB, should_stop))
        text = data.decode("utf-8", "replace")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        write_atomic(path, text.encode("utf-8"))
        return text

    def json(self, url, **kwargs):
        try:
            return json.loads(self.text(url, **kwargs))
        except ValueError as e:
            raise SourceError("The server sent an answer that cannot be read.") from e

    def size(self, url, should_stop=None):
        """``(bytes, etag)`` según las cabeceras, sin descargar."""
        answer = self._open(url, "HEAD", should_stop)
        with answer:
            length = answer.headers.get("Content-Length")
            return (int(length) if length and length.isdigit() else None,
                    answer.headers.get("ETag", "").strip('W/"'))

    @staticmethod
    def _blocks(answer, max_mb, should_stop, progress=None):
        import requests
        limit, done = int(max_mb * 2 ** 20), 0
        declared = answer.headers.get("Content-Length", "")
        total = int(declared) if declared.isdigit() else None
        if total is not None and total > limit:
            raise SourceError("The file is larger than {} MB.", max_mb)
        try:
            for block in answer.iter_content(_CHUNK):
                check(should_stop)
                done += len(block)
                if done > limit:
                    raise SourceError("The file is larger than {} MB.", max_mb)
                if progress is not None:
                    progress(done, total)
                yield block
        except requests.RequestException as e:
            raise SourceError("The connection was lost.") from e

    def download(self, url, path, max_mb=DEFAULT_MAX_MB, md5=None, sha256=None,
                 progress=None, should_stop=None):
        """Descarga en ``path`` y devuelve su SHA-256. Si algo falla no queda nada a medias."""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        partial = path + ".part"
        sha, other = hashlib.sha256(), hashlib.md5(usedforsecurity=False)
        try:
            with self._open(url, should_stop=should_stop) as answer, open(partial, "wb") as f:
                for block in self._blocks(answer, max_mb, should_stop, progress):
                    f.write(block)
                    sha.update(block)
                    other.update(block)
            if (md5 and other.hexdigest() != md5.lower()) \
                    or (sha256 and sha.hexdigest() != sha256.lower()):
                raise SourceError("The downloaded file does not match its checksum.")
            os.replace(partial, path)
        finally:
            if os.path.exists(partial):
                os.remove(partial)
        return sha.hexdigest()


def _sleep(seconds, should_stop):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        check(should_stop)
        time.sleep(min(.1, seconds))
