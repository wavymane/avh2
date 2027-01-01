"""Búsqueda CLIP y verificación visual local para el revisor."""
import base64
import hashlib
from http.client import IncompleteRead
from contextlib import contextmanager, ExitStack, closing
import io
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from catalog import EXTENSIONS, GROUP, Photo, accessory_name, digest, fields, filename, ranked

DATA = Path.home() / '.local/share/revisor-tenis'
MODEL = 'qwen3-vl:4b-instruct'
OLLAMA = Path.home() / '.local/share/nexo/runtime/bin/ollama'
INBOX = Path.home() / 'Descargas/catalogo/renombradas'


def catalog_photos(folder):
    DATA.mkdir(parents=True, exist_ok=True)
    photos = []
    with closing(sqlite3.connect(DATA / 'clip.sqlite')) as db, db:
        db.execute('CREATE TABLE IF NOT EXISTS thumbnails_v1(hash TEXT PRIMARY KEY, pixels BLOB, ext TEXT, views BLOB, palettes BLOB)')
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in EXTENSIONS or path.is_symlink() or not path.is_file():
                continue
            key = digest(path)
            row = db.execute('SELECT pixels, ext, views, palettes FROM thumbnails_v1 WHERE hash=?', (key,)).fetchone()
            if row:
                photo = Photo(path, key, row[0], row[1], np.frombuffer(row[2], np.float32).reshape(4, 24, 24, 3),
                              np.frombuffer(row[3], np.float64).reshape(2, 64))
            else:
                photo = Photo.read(path)
                db.execute('INSERT OR REPLACE INTO thumbnails_v1 VALUES (?,?,?,?,?)',
                           (photo.file_hash, photo.pixels, photo.extension, photo.views.tobytes(), photo.palettes.tobytes()))
            photos.append(photo)
    return photos


def image(path, size):
    with Image.open(path) as original:
        rgb = ImageOps.exif_transpose(original).convert('RGB')
        return ImageOps.contain(rgb, (size, size), Image.Resampling.BICUBIC)


def index(photos):
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA / 'clip.sqlite')
    vectors = {}
    try:
        db.execute('CREATE TABLE IF NOT EXISTS angles_v1(hash TEXT PRIMARY KEY, vector BLOB)')
        session = None
        for photo in photos:
            key = photo.file_hash
            row = db.execute('SELECT vector FROM angles_v1 WHERE hash=?', (key,)).fetchone()
            if row:
                vectors[key] = np.frombuffer(row[0], dtype=np.float32).reshape(3, -1)
                continue
            if session is None:
                version = f'python{sys.version_info.major}.{sys.version_info.minor}'
                packages = Path(__file__).resolve().parents[3] / 'nexo/.venv/lib' / version / 'site-packages'
                if str(packages) not in sys.path:
                    sys.path.append(str(packages))
                import onnxruntime as ort
                opts = ort.SessionOptions()
                opts.intra_op_num_threads = 4
                session = ort.InferenceSession(str(DATA / 'clip.onnx'), opts)
            original = image(photo.path, 448)
            rgb = ImageOps.pad(original, (224, 224), color='#808080')
            center = ImageOps.fit(original, (224, 224), bleed=.07)
            pixels = np.stack([rgb, ImageOps.mirror(rgb), center]) / 255
            pixels = (pixels - [0.48145466, 0.4578275, 0.40821073]) / [0.26862954, 0.26130258, 0.27577711]
            tensor = pixels.transpose(0, 3, 1, 2).astype(np.float32)
            vector = session.run(['image_embeds'], {'pixel_values': tensor})[0]
            vectors[key] = vector / np.linalg.norm(vector, axis=1, keepdims=True)
            db.execute('INSERT OR REPLACE INTO angles_v1 VALUES (?, ?)', (key, vectors[key].tobytes()))
            if len(vectors) % 25 == 0:
                db.commit()
        db.commit()
        return vectors
    finally:
        db.close()


def catalog_name(path):
    model, _, _, color = fields(path)
    model = re.sub(r'\s+(?:-\s*)?\d+\s+(?:D|H|NIÑ)$', '', model, flags=re.I)
    model = re.sub(r'\bREF\s+\d+$', 'REF', model, flags=re.I)
    return model, color


def tones_of(color):
    words = re.findall(r'[a-záéíóúñ]+', color.lower())
    aliases = {'blanca': 'blanco', 'negra': 'negro', 'roja': 'rojo', 'rosado': 'rosa',
               'rosada': 'rosa', 'marrón': 'café', 'plata': 'plateado', 'dorado': 'oro'}
    return {aliases.get(word, word) for word in words if word not in {'y', 'con', 'de', 'en'}}


def primary(color):
    return tones_of(re.split(r'\s+(?:con|y)\s+|,', color.lower())[0])


def model_key(model):
    name = ' '.join(model.upper().split())
    if re.search(r'\bREF\b', name):
        return ''
    name = re.sub(r'^AD ', 'ADIDAS ', name)
    name = re.sub(r'^NB ', 'NEW BALANCE ', name)
    name = re.sub(r'^NIKE DN$', 'NIKE AIR MAX DN', name)
    name = re.sub(r'^NIKE AF1\b', 'NIKE AIR FORCE 1', name)
    name = re.sub(r'^(LV|LUIS VUITTON)\b', 'LOUIS VUITTON', name)
    return name if ' ' in name and name not in ('NEW BALANCE', 'LOUIS VUITTON', 'UNDER ARMOUR') else ''


def similarity(left, right):
    return float((left @ right.T).max())


def duplicate_pairs(photos):
    vectors = index(photos)
    tags = []
    pairs = []
    for photo in photos:
        model, color = catalog_name(photo.path)
        key, tones = model_key(model), tones_of(color)
        for other, other_key, other_tones, main in tags:
            if photo.pixels == other.pixels:
                pairs.append((2., 'Imagen idéntica', other, photo))
                continue
            same_label = key and key == other_key and tones and tones == other_tones
            if not same_label and not (tones & other_tones):
                continue
            score = similarity(vectors[photo.file_hash], vectors[other.file_hash])
            # Negro con blanco y blanco con negro suelen ser dos variantes distintas.
            if same_label and score >= .72 and primary(color) == main:
                pairs.append((score, 'Modelo y colores coinciden · verifica ambos ángulos', other, photo))
            elif score >= .945 and tones == other_tones:
                pairs.append((score, 'Parecido visual alto · verifica el modelo', other, photo))
        tags.append((photo, key, tones, primary(color)))
    return sorted(pairs, key=lambda pair: -pair[0])


def suggest(path, model, color):
    original, price, sizes, old_color = fields(path)
    copy = re.search(r'\s+\((\d+)\)$', sizes)
    if copy:
        sizes = sizes[:copy.start()]
    ref = re.fullmatch(r'(?:(.*?)\s+)?REF[. -]*(\d+.*)?', original.strip(), re.I)
    model = ' '.join(model.upper().split())
    if ref:
        brand, number = ref.groups()
        if not model or re.search(r'\bREF\b', model):
            model = f'{brand or model.split("REF")[0].strip()} REF'.strip()
        original = f'{model} {number or ""}'.strip()
    colors = re.split(r'\s+(?:con|y)\s+|,\s*', color.strip().lower())
    color = old_color or ' con '.join(dict.fromkeys(c for c in colors if c)).capitalize()
    extra = path.stem.split('_')[4 if old_color else 3:]
    if copy:
        extra.append(copy[1])
    if not color or not price or not sizes:
        base = f'{original}_{price}_{sizes}_color-{color}'
    else:
        base = filename([original, price, sizes, color], '')
    return '_'.join([base, *extra]) + path.suffix


def encoded(photos):
    # Ollama reserva un mínimo de tokens por imagen. Una lámina evita
    # procesar cinco contextos visuales y mantiene la foto nueva más grande.
    board = Image.new('RGB', (896 if len(photos) > 1 else 448, 448), 'white')
    draw = ImageDraw.Draw(board)
    for i, photo in enumerate(photos):
        size = 224 if i else 448
        x = 448 + (i - 1) % 2 * size if i else 0
        y = (i - 1) // 2 * size if i else 0
        tile = image(photo.path, size - 4)
        board.paste(tile, (x + (size - tile.width) // 2, y + (size - tile.height) // 2))
        draw.rectangle((x, y, x + 30, y + 28), fill='black')
        draw.text((x + 6, y + 2), str(i), fill='white', font_size=22)
    stream = io.BytesIO()
    board.save(stream, 'JPEG', quality=94)
    return base64.b64encode(stream.getvalue()).decode()


@contextmanager
def local_server():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    host = f'127.0.0.1:{port}'
    env = dict(os.environ, OLLAMA_HOST=host, OLLAMA_MODELS=str(DATA / 'models'),
               OLLAMA_NO_CLOUD='1', OLLAMA_NUM_PARALLEL='1')
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with subprocess.Popen([OLLAMA, 'serve'], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError('No se pudo iniciar Ollama local.')
                try:
                    with client.open(f'http://{host}/api/version', timeout=1):
                        break
                except OSError:
                    time.sleep(.1)
            yield client, host
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()


VERDICTS = ('igual', 'variante', 'duda', 'distinto')


def parse_answer(text, count):
    if not isinstance(text, str):
        raise ValueError('Falta la respuesta de la IA.')
    result = json.loads(text)
    if (not isinstance(result, dict) or not isinstance(result.get('seguro'), bool)
            or not all(isinstance(result.get(k), str) for k in ('marca', 'modelo', 'color'))
            or not all(result.get(f'foto{i}') in VERDICTS for i in range(1, count))):
        raise ValueError('Faltan datos válidos en la respuesta de la IA.')
    return result


class AnalysisStopped(Exception):
    pass


def ask(photos, server, stop, accessory=None):
    client, host = server
    fields_schema = {
        'marca': {'type': 'string'}, 'modelo': {'type': 'string'},
        'seguro': {'type': 'boolean'}, 'color': {'type': 'string'},
    }
    for i in range(1, len(photos)):
        fields_schema[f'foto{i}'] = {'type': 'string', 'enum': VERDICTS}
    payload = {
        'model': MODEL, 'stream': False, 'keep_alive': '3m',
        'options': {'temperature': 0, 'num_ctx': 4096},
        'format': {'type': 'object', 'properties': fields_schema, 'required': list(fields_schema),
                   'additionalProperties': False},
        'images': [encoded(photos)],
        'prompt': (
            'Identifica SOLO el calzado de la foto grande 0 a la izquierda. Ignora fondo, caja, manos y texto externo. '
            'marca: solo si el logo del zapato es reconocible; modelo: nombre exacto sin marca ni colores, '
            'vacío si hay dudas. seguro=true solo con detalles distintivos del modelo. '
            'color: colores visibles del zapato en español, el de mayor superficie primero, separados por " con ". '
            'Compara cada miniatura numerada de la derecha con la foto 0: foto1 es la miniatura 1, etc. '
            'igual exige mismo modelo, paneles, suela Y distribución de colores aunque cambie el ángulo. '
            'variante solo para el mismo modelo con colores distintos. duda solo si parece el mismo calzado '
            'pero faltan detalles. Si solo coincide marca, estilo o color usa distinto. No inventes referencias.'
        ),
    }
    if accessory:
        payload['prompt'] = (
            f'Analiza el producto de la foto 0. Colección: {accessory}. Ignora el fondo, manos y caja. '
            'marca: solo si es reconocible en el producto; si no, cadena vacía. '
            'modelo: nombre exacto sin marca, vacío si no es identificable. seguro: true solo si confirmas el modelo. '
            'color: colores del producto en español, principal primero, separados por " con ". '
            'No inventes referencias, precios ni atributos.'
        )
    prompt = payload['prompt']
    for attempt, limit in enumerate((512, 768, 1024)):
        if stop.is_set() or (attempt and stop.wait(.5 * attempt)):
            raise AnalysisStopped()
        payload['options']['num_predict'] = limit
        if attempt:
            # Con temperatura cero, repetir la misma petición puede repetir el mismo corte.
            payload['prompt'] = prompt + (
                ' Devuelve solo el JSON completo, sin explicaciones ni repeticiones. '
                'Escribe cada color visible una sola vez.'
            )
        request = urllib.request.Request(f'http://{host}/api/generate', json.dumps(payload).encode(),
                                         {'Content-Type': 'application/json'})
        try:
            with client.open(request, timeout=180) as response:
                data = json.load(response)
            if not isinstance(data, dict) or data.get('done') is False or data.get('done_reason') == 'length':
                raise ValueError('Respuesta incompleta.')
            return parse_answer(data.get('response'), len(photos))
        except urllib.error.HTTPError as error:
            error.close()
            if error.code == 404:
                raise RuntimeError('No se encontró el modelo de IA local. Revisa su instalación.') from error
            if error.code < 500 and error.code not in (408, 429):
                raise RuntimeError('La IA local no pudo procesar esta foto. Revisa el archivo.') from error
            reason = 'La IA local no pudo completar el análisis'
        except (OSError, IncompleteRead):
            reason = 'Se interrumpió la comunicación con la IA local'
        except ValueError:
            reason = 'La IA devolvió datos incompletos o inválidos'
    raise RuntimeError(f'{reason} tras 3 intentos. Pulsa «Reintentar análisis» o completa el nombre manualmente.')


class NeedsVision(Exception):
    pass


def accessory_reviews(batch, catalog, collection, stop, previous):
    catalog_paths = {c.path for c in catalog}
    pending = {p.path for p in batch if p.path not in previous and p.path not in catalog_paths}
    if not pending:
        return
    prefix = {'relojes': 'R', 'gafas': 'G', 'manillas': 'M', 'combos': 'C', 'gorras': 'GO'}[collection]
    numbers = [int(m[1]) for p in catalog + batch
               if (m := re.search(rf'\bREF {prefix}(\d+)_', p.path.name, re.I))]
    start = max(numbers, default=0) + 1
    others = list({p.path: p for p in catalog + batch}.values())
    groups = {}
    for p in batch:
        match = GROUP.match(p.path.name)
        if match:
            groups[p.path] = (p.path.parent, match[1], match[2])
    try:
        vectors = index(others)
    except Exception:
        vectors = {}
    for position, photo in enumerate(batch, start):
        if stop.is_set():
            return
        if photo.path not in pending:
            continue
        matches, candidates = [], []
        for other in others:
            if other.path == photo.path:
                continue
            if photo.pixels == other.pixels:
                matches.append(('Imagen idéntica', other))
            elif photo.path in groups and groups[photo.path] == groups.get(other.path):
                matches.append((f'Grupo {groups[photo.path][1]} · compara ambas fotos', other))
            elif vectors:
                score = similarity(vectors[photo.file_hash], vectors[other.file_hash])
                if score >= .82:
                    candidates.append((score, other))
        matches.sort(key=lambda pair: pair[1].path in catalog_paths)
        candidates.sort(key=lambda pair: -pair[0])
        matches.extend(('Parecido visual · verifica modelo y color', p) for _, p in candidates[:4])
        name = accessory_name(photo, collection, f'{prefix}{position:03}')
        note = 'Verifica marca, precio base y género. Completa el color o pulsa «Sugerir con IA».'
        if not vectors:
            note += ' Comparación visual no disponible; se muestran grupos y copias exactas.'
        yield photo, (matches, name, note, False)


def analyze_batch(batch, catalog, folder, stop, previous=()):
    others = list({p.path: p for p in catalog + batch}.values())
    with ExitStack() as stack:
        db = stack.enter_context(closing(sqlite3.connect(DATA / 'clip.sqlite')))
        db.execute('CREATE TABLE IF NOT EXISTS results (key TEXT PRIMARY KEY, answer TEXT)')
        server = None
        pending = [p for p in batch if p.path.parent != folder and p.path not in previous]
        if not pending:
            return
        # Entregar copias exactas incluso si el modelo visual no está instalado.
        exact_matches = {}
        for photo in pending.copy():
            if stop.is_set():
                return
            exact = [('Imagen idéntica', p) for p in others if p.path != photo.path and p.pixels == photo.pixels]
            exact_matches[photo] = exact
            same = next((p for _, p in exact if p.path.parent == folder), None)
            if same:
                model, color = catalog_name(same.path)
                if not re.search(r'\bREF\b', model):
                    pending.remove(photo)
                    try:
                        name = suggest(photo.path, model, color)
                        yield photo, (exact, name, 'Nombre basado en la imagen del catálogo.', False)
                    except ValueError as error:
                        yield photo, (exact, photo.path.name, f'Corrige el nombre: {error}', False)
        if not pending:
            return
        vectors = index(others)
        distances = {}

        def answer(photos):
            nonlocal server
            # El orden de las miniaturas determina qué significa «foto1», etc.
            key = hashlib.sha256((MODEL + ':v1:' + ''.join(p.file_hash for p in photos)).encode()).hexdigest()
            cached = db.execute('SELECT answer FROM results WHERE key=?', (key,)).fetchone()
            if cached:
                try:
                    return parse_answer(cached[0], len(photos))
                except ValueError:
                    pass  # Solo sustituir la entrada dañada cuando haya una respuesta válida.
            if quick:
                raise NeedsVision()
            if server is None:
                server = stack.enter_context(local_server())
            result = ask(photos, server, stop)
            with db:
                db.execute('INSERT OR REPLACE INTO results VALUES (?,?)', (key, json.dumps(result)))
            return result

        for quick in (True, False):
            for photo in pending.copy():
                if stop.is_set():
                    return
                try:
                    review = (*compare(photo, others, folder, vectors, answer, distances, exact_matches[photo]), False)
                except NeedsVision:
                    continue
                except AnalysisStopped:
                    return
                except Exception as error:
                    review = (exact_matches[photo], photo.path.name, f'Requiere revisión manual: {error}', True)
                pending.remove(photo)
                yield photo, review


def compare(source, others, folder, vectors, answer, distances, exact):
    same = next((p for _, p in exact if p.path.parent == folder), None)
    if same:
        model, color = catalog_name(same.path)
        # La propia ficha antigua puede estar pendiente de identificación.
        try:
            info = answer([source])
            if info['seguro'] is True and info['marca'] and info['modelo']:
                model = f"{info['marca']} {info['modelo']}"
        except (OSError, ValueError, KeyError, RuntimeError):
            pass
        return exact, suggest(source.path, model, color), 'La foto del catálogo tiene REF. Verifica el nombre.'

    # Las distancias de composición solo sirven para reconocer copias recomprimidas.
    if source not in distances:
        distances[source] = [(d, p) for d, p in ranked(source, others) if 0 <= d < .012]
    near = distances[source]
    if near:
        same = next((p for _, p in near if p.path.parent == folder), None)
        if same:
            model, color = catalog_name(same.path)
            return exact + [('Posible copia de la misma toma', p) for _, p in near], suggest(source.path, model, color), 'Verifica los detalles de la toma.'

    if not vectors:
        raise RuntimeError('Índice visual no disponible.')
    vector = vectors[source.file_hash]
    scores = sorted(((similarity(vector, vectors[p.file_hash]), p) for p in others
                     if p.path != source.path and p.pixels != source.pixels), key=lambda x: -x[0])
    candidates = [(s, p) for s, p in scores[:4] if s >= .80]
    name, _, _, color = fields(source.path)
    if not candidates and color and not re.search(r'\bREF\b', name, re.I):
        return exact, source.path.name, 'No se encontró este modelo y color en el catálogo.'
    result = answer([source, *(p for _, p in candidates)])
    brand = result['marca'].strip().upper()
    model = result['modelo'].strip().upper()
    if brand in ('UNKNOWN', 'DESCONOCIDA', 'N/A', 'NINGUNA'):
        brand = ''
    if not brand or result['seguro'] is not True or model in ('UNKNOWN', 'DESCONOCIDO', 'N/A'):
        model = ''
    identity = f'{brand} {model.removeprefix(brand).strip()}'.strip() if model else f'{brand} REF'.strip()
    color = result['color']
    matches, variants, uncertain = [], [], []
    for i, (score, photo) in enumerate(candidates, 1):
        verdict = result[f'foto{i}']
        known, tones = catalog_name(photo.path)
        in_catalog = photo.path.parent == folder
        known_key = model_key(known) or known.upper()
        if in_catalog and brand and not known_key.startswith(brand + ' ') and known_key != brand:
            continue
        if in_catalog and verdict != 'distinto':
            if model and 'REF' not in known and model not in known_key and known_key not in identity:
                continue
            if verdict in ('igual', 'duda') and tones_of(color) != tones_of(tones):
                if model and model in known and color and tones:
                    verdict = 'variante'
                else:
                    continue
        if verdict == 'igual' and score >= .84:
            matches.append(('Posible mismo modelo y color · verifica', photo))
            if in_catalog and same is None:
                same = photo
                identity, color = known, tones
        elif verdict == 'variante' and score >= .85:
            variants.append(('Posible nueva variante · otro color', photo))
        elif verdict in ('duda', 'igual') and score >= .86:
            uncertain.append(('Requiere revisión', photo))
    # Un ángulo nuevo puede dejar el modelo correcto fuera de las cuatro miniaturas.
    # El nombre inferido de la foto solo recupera candidatos para revisión manual.
    recognized = model_key(f'{brand} {model.removeprefix(brand).strip()}') if model else ''
    seen = {p for _, p in matches + uncertain}
    for score, photo in scores:
        if not recognized or score < .72:
            break
        if photo in seen or photo.path.parent != folder:
            continue
        known, tones = catalog_name(photo.path)
        if (recognized == model_key(known) and tones and tones_of(result['color']) == tones_of(tones)
                and primary(result['color']) == primary(tones)):
            uncertain.append(('Posible otro ángulo · verifica el modelo y los colores', photo))
    choices = exact + (matches + uncertain[:3] or variants[:1])
    note = 'Nombre sugerido por IA · confirma modelo y color.'
    if not choices:
        note = 'No se encontró este modelo y color en el catálogo. Verifica el nombre sugerido.'
    if not model and same is None:
        note += ' Modelo sin confirmar: se conserva REF.'
    return choices, suggest(source.path, identity, color), note
