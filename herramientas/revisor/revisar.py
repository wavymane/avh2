#!/usr/bin/env python3
import sys
from datetime import datetime
from pathlib import Path
from threading import Event, Thread

sys.dont_write_bytecode = True
import gi

gi.require_version('Gtk', '4.0')
from gi.repository import Gio, GLib, Gtk
from catalog import (ACTIONS, COLLECTIONS, EXTENSIONS, PREFIXES, Decision, Photo, Repository,
                     collection_of, commit_message, digest, filename)
from vision import INBOX, accessory_reviews, analyze_batch, ask, catalog_photos, duplicate_pairs, local_server


def output_name(photo, text, collection='zapatos'):
    name = text.strip()
    if any(char in '/\\' or ord(char) < 32 for char in name) or len(name.encode()) > 255:
        raise ValueError('El nombre no puede contener rutas, caracteres de control ni superar 255 bytes.')
    path = Path(name)
    expected = {'.jpg', '.jpeg'} if photo.extension == '.jpg' else {photo.extension}
    if path.suffix.lower() not in expected:
        raise ValueError(f'Conserva la extensión de la imagen ({photo.extension}).')
    parts = path.stem.split('_')
    if len(parts) < 4 or not parts[3].startswith('color-'):
        raise ValueError('Usa MODELO_PRECIO_TALLAS o GÉNERO_color-Color, seguido de la extensión.')
    base = filename([*parts[:3], parts[3][6:]], '', collection)
    return '_'.join([base, *parts[4:]]) + path.suffix


def description(decision):
    if decision.action == 'delete' and decision.target is decision.source:
        return f'Eliminar del catálogo: {decision.source.path.name}'
    if decision.action == 'replace' and decision.target is decision.source:
        return f'Renombrar: {decision.source.path.name} → {decision.name}'
    return decision.description()


def row():
    return Gtk.Box(spacing=8)


def column():
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)


def button(box, title, callback):
    widget = Gtk.Button(label=title)
    widget.connect('clicked', lambda _: callback())
    box.append(widget)
    return widget


def label(box, text):
    widget = Gtk.Label(label=text, xalign=0, wrap=True, selectable=True)
    box.append(widget)
    return widget


class Reviewer:
    def __init__(self, app):
        self.repo = Repository(Path(__file__).resolve().parents[2])
        self.win = Gtk.ApplicationWindow(application=app, title='A&V H² · Revisor de fotos')
        self.win.set_default_size(1080, 810)
        self.body = column()
        for side in ('top', 'start', 'end', 'bottom'):
            getattr(self.body, 'set_margin_' + side)(12)
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(self.body)
        self.win.set_child(scroll)
        self.batch, self.catalog, self.decisions = [], {}, {}
        self.collections = {}
        self.drafts = {}
        self.reviews = {}
        self.removals = {}
        self.analyzing = False
        self.stop = Event()
        self.i = self.j = 0
        self.busy = False
        self.win.connect('close-request', self.close_request)
        bar = row()
        self.body.append(bar)
        self.inbox = button(bar, 'Cargar renombradas', self.load_inbox)
        self.inbox.set_tooltip_text(str(INBOX))
        self.inbox.add_css_class('suggested-action')
        self.choose = button(bar, 'Seleccionar fotos…', self.select)
        self.back = button(bar, '← Foto anterior', lambda: self.move(-1))
        self.next = button(bar, 'Foto siguiente →', lambda: self.move(1))
        self.finish = button(bar, 'Revisar y publicar…', self.summary)
        self.retry = button(bar, 'Reintentar push pendiente', lambda: self.work(self.repo.push_pending, self.done))
        tools = row()
        self.body.append(tools)
        self.folder_button = button(tools, 'Cargar carpeta…', self.select_folder)
        label(tools, 'Colección:')
        self.collection = Gtk.DropDown.new_from_strings(list(COLLECTIONS.values()))
        self.collection.set_tooltip_text('Para abrir el catálogo, buscar duplicados o cargar fotos sin colección identificable.')
        tools.append(self.collection)
        self.open_catalog = button(tools, 'Abrir colección', lambda: self.load_folder(self.repo.folders[self.selected_collection()]))
        self.duplicates = button(tools, 'Buscar duplicados', self.scan)
        self.removal_count = label(tools, '')
        self.status = label(self.body, 'Carga una carpeta completa o selecciona varias fotos.')
        self.meter = Gtk.ProgressBar(show_text=True)
        self.body.append(self.meter)
        self.editor = column()
        self.body.append(self.editor)
        panels = row()
        panels.set_homogeneous(True)
        self.editor.append(panels)
        self.captions, self.pictures, self.trash_buttons = [], [], []
        for title in ['Foto seleccionada', 'Comparación']:
            panel = column()
            panels.append(panel)
            label(panel, title)
            pic = Gtk.Picture(can_shrink=True)
            pic.set_size_request(200, 255)
            pic.set_vexpand(True)
            panel.append(pic)
            self.pictures.append(pic)
            self.captions.append(label(panel, ''))
            photo_actions = row()
            panel.append(photo_actions)
            self.zoom_button = button(photo_actions, 'Ampliar', lambda p=pic: self.zoom(p))
            side = len(self.trash_buttons)
            self.trash_buttons.append(button(photo_actions, 'Enviar a la papelera…', lambda s=side: self.trash_photo(s)))
        nav = row()
        self.editor.append(nav)
        self.ready_button = button(nav, 'Otra foto lista', self.go_ready)
        self.prev_match = button(nav, '← Coincidencia anterior', lambda: self.match(-1))
        self.next_match = button(nav, 'Otra coincidencia →', lambda: self.match(1))
        self.retry_ai = button(nav, 'Reintentar análisis', self.retry_analysis)
        self.note = label(self.editor, '')
        self.suggest_ai = button(nav, 'Sugerir con IA', self.suggest_accessory)
        self.swap = button(nav, 'Revisar la derecha', self.review_other)
        self.format = label(self.editor, '')
        self.name_entry = Gtk.Entry(hexpand=True)
        self.editor.append(self.name_entry)
        self.name_handler = self.name_entry.connect('changed', self.edit_name)
        actions = row()
        self.editor.append(actions)
        self.buttons = {key: button(actions, text, lambda k=key: self.decide(k)) for key, text in ACTIONS.items()}
        self.buttons['add'].set_label('Añadir al catálogo local')
        self.skip_rest = button(actions, 'Omitir pendientes…', self.skip_pending)
        self.progress = label(self.editor, '')
        self.controls()
        self.win.present()

    def selected_collection(self):
        return list(COLLECTIONS)[self.collection.get_selected()]

    def in_catalog(self, photo):
        return photo.path.parent in self.repo.folders.values()

    def confirm(self, message, action, callback):
        dialog = Gtk.AlertDialog(message=message, buttons=['Cancelar', action])
        dialog.set_cancel_button(0)
        dialog.set_default_button(0)

        def chosen(obj, result):
            if obj.choose_finish(result) == 1:
                callback()

        dialog.choose(self.win, None, chosen)

    def skip_pending(self):
        pending = [p for p in self.batch if p.path not in self.decisions]

        def skip():
            for photo in pending:
                self.decisions[photo.path] = Decision('skip', photo, collection=self.collections[photo.path])
            self.show_photo()

        self.confirm(f'¿Omitir las {len(pending)} fotos sin decisión? Se conservarán sus archivos.', 'Omitir', skip)

    def trash_photo(self, side=0):
        left = self.batch[self.i]
        right = self.matches[self.j][1] if self.matches else None
        photo, keep = (right, left) if side else (left, right)
        if photo is None or photo not in self.batch:
            return
        path = photo.path
        if self.analyzing or path.is_relative_to(self.repo.root):
            return

        def trash():
            try:
                if path.resolve() != path or digest(path) != photo.file_hash:
                    raise ValueError('La foto cambió desde que se cargó. Vuelve a cargarla.')
                if not Gio.File.new_for_path(str(path)).trash(None):
                    raise ValueError('La papelera no está disponible.')
            except (GLib.Error, OSError, ValueError) as error:
                self.status.set_text(f'No se pudo enviar a la papelera: {error}')
                return
            self.batch.remove(photo)
            for mapping in (self.reviews, self.decisions, self.drafts, self.collections):
                mapping.pop(path, None)
            for key, (matches, *rest) in self.reviews.items():
                self.reviews[key] = ([(label, p) for label, p in matches if p.path != path], *rest)
            self.i = self.batch.index(keep) if keep in self.batch else min(self.i, max(0, len(self.batch) - 1))
            if self.batch:
                self.show_photo()
            else:
                self.controls()
            self.status.set_text(f'Foto enviada a la papelera: {path.name}')

        self.confirm(f'¿Enviar la foto local a la papelera ahora?\n{path}\nLas copias ya guardadas en el catálogo se conservarán.',
                     'Enviar a la papelera', trash)

    def review_other(self):
        other = self.matches[self.j][1]
        self.i = next(i for i, p in enumerate(self.batch) if p.path == other.path)
        self.show_photo()

    def suggest_accessory(self):
        photo = self.batch[self.i]
        collection = self.collections[photo.path]
        path = Path(self.name_entry.get_text())
        parts = path.stem.split('_')
        if len(parts) < 4 or not parts[3].startswith('color-'):
            self.status.set_text('Revisa el formato del nombre antes de pedir la sugerencia.')
            return

        def analyze():
            with local_server() as server:
                return ask([photo], server, self.stop, COLLECTIONS[collection])

        def apply(info):
            model, _, ref = parts[0].partition(' REF ')
            brand = info['marca'].strip().upper()
            detail = info['modelo'].strip().upper() if info['seguro'] else ''
            if model == PREFIXES[collection] and ref:
                parts[0] = ' '.join(filter(None, (model, brand, detail, 'REF', ref)))
            if parts[3] == 'color-':
                parts[3] += info['color'].strip().capitalize()
            self.name_entry.set_text('_'.join(parts) + path.suffix)
            identity = ' '.join(filter(None, (brand, detail))) or 'marca sin confirmar'
            self.status.set_text(f'IA: {identity} · {info["color"]}. Verifica el nombre y los colores antes de añadir.')

        self.work(analyze, apply)
        self.status.set_text('Analizando la marca y los colores en este equipo…')

    def close_request(self, *_):
        if self.busy:
            return True
        pending = any(d.action in ('replace', 'delete') for d in self.decisions.values())
        if (pending or self.removals or len(self.batch) > len(self.decisions)) and not self.repo.state.exists():
            dialog = Gtk.AlertDialog(message='¿Cerrar y perder la revisión pendiente? Las fotos añadidas al catálogo local se conservarán.', buttons=['Volver', 'Cerrar'])
            dialog.set_cancel_button(0)
            def close(obj, result):
                if obj.choose_finish(result) == 1:
                    self.stop.set()
                    self.win.destroy()
            dialog.choose(self.win, None, close)
            return True
        self.stop.set()
        return False

    def controls(self):
        pending = self.repo.state.exists()
        self.retry.set_visible(pending)
        self.choose.set_sensitive(not pending and not self.analyzing)
        self.open_catalog.set_sensitive(not pending and not self.analyzing)
        for trash in self.trash_buttons:
            trash.set_sensitive(not self.analyzing)
        self.skip_rest.set_sensitive(not self.analyzing and len(self.decisions) < len(self.batch))
        self.suggest_ai.set_sensitive(not self.analyzing)
        self.folder_button.set_sensitive(not pending and not self.analyzing)
        self.duplicates.set_sensitive(not pending and not self.analyzing)
        self.removal_count.set_text(f'{len(self.removals)} fotos marcadas para eliminar' if self.removals else '')
        self.inbox.set_sensitive(not pending and not self.analyzing)
        self.retry_ai.set_sensitive(not self.analyzing)
        self.meter.set_visible(bool(self.batch) and not pending)
        if self.batch:
            count = sum(self.ready(p) for p in self.batch)
            self.meter.set_fraction(count / len(self.batch))
            self.meter.set_text(f'{count} de {len(self.batch)} listas · {len(self.decisions)} revisadas')
            self.ready_button.set_sensitive(self.next_ready() is not None)
        self.editor.set_visible(bool(self.batch) and not pending)
        self.back.set_sensitive(not pending and self.i > 0)
        self.next.set_sensitive(not pending and self.i + 1 < len(self.batch))
        self.finish.set_sensitive(not pending and not self.analyzing and len(self.decisions) == len(self.batch))

    def ready(self, photo):
        return self.in_catalog(photo) or photo.path in self.reviews

    def next_ready(self):
        return next((i for i, p in enumerate(self.batch)
                     if i != self.i and self.ready(p) and p.path not in self.decisions), None)

    def go_ready(self):
        target = self.next_ready()
        if target is not None:
            self.i = target
            self.show_photo()

    def work(self, task, success):
        self.busy = True
        self.body.set_sensitive(False)
        self.status.set_text('Procesando…')

        def complete(value, error):
            self.busy = False
            self.body.set_sensitive(True)
            if error:
                self.status.set_text(error)
            else:
                success(value)
            self.controls()
            return False

        def run():
            try:
                value = task()
            except Exception as exc:
                GLib.idle_add(complete, None, str(exc))
            else:
                GLib.idle_add(complete, value, '')
        Thread(target=run, daemon=True).start()

    def select(self):
        dialog = Gtk.FileDialog(title='Fotos para añadir o renombrar', accept_label='Revisar selección')
        if INBOX.is_dir():
            dialog.set_initial_folder(Gio.File.new_for_path(str(INBOX)))
        filt = Gtk.FileFilter()
        filt.set_name('Fotos del catálogo')
        for ext in EXTENSIONS:
            filt.add_suffix(ext[1:])
        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(filt)
        dialog.set_filters(filters)
        dialog.set_default_filter(filt)

        def selected(obj, result):
            try:
                files = obj.open_multiple_finish(result)
            except GLib.Error as error:
                if not error.matches(Gtk.DialogError.quark(), Gtk.DialogError.DISMISSED):
                    self.status.set_text(f'No se pudieron seleccionar las fotos: {error.message}')
                return
            self.load([Path(f.get_path()).resolve() for f in files if f.get_path() and not Path(f.get_path()).is_symlink()])
        dialog.open_multiple(self.win, None, selected)

    def select_folder(self):
        dialog = Gtk.FileDialog(title='Selecciona una carpeta de fotos', accept_label='Cargar carpeta')
        dialog.set_initial_folder(Gio.File.new_for_path(str(Path.home() / 'Descargas')))

        def selected(obj, result):
            try:
                folder = obj.select_folder_finish(result).get_path()
            except GLib.Error as error:
                if not error.matches(Gtk.DialogError.quark(), Gtk.DialogError.DISMISSED):
                    self.status.set_text(f'No se pudo seleccionar la carpeta: {error.message}')
                return
            if folder:
                self.load_folder(Path(folder))
            else:
                self.status.set_text('Elige una carpeta local.')

        dialog.select_folder(self.win, None, selected)

    def load_inbox(self):
        self.load_folder(INBOX)

    def load_folder(self, folder):
        try:
            paths = [p.resolve() for p in sorted(folder.iterdir())
                     if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS]
        except OSError as error:
            self.status.set_text(f'No se pudo abrir {folder}: {error}')
            return
        if not paths:
            self.status.set_text(f'No hay fotos en {folder}.')
            return
        self.load(paths)

    def scan(self):
        folder = self.repo.folders[self.selected_collection()]
        def read_pairs():
            pairs = duplicate_pairs(catalog_photos(folder))
            paths = {p.path for _, _, left, right in pairs for p in (left, right)}
            return pairs, {path: self.added_date(path) for path in paths}

        self.work(read_pairs, self.show_pairs)
        self.status.set_text('Buscando posibles duplicados entre las fotos del catálogo…')

    def added_date(self, path):
        # Seguir los cambios de nombre por precio o tallas, pero no una foto reemplazada.
        try:
            stamp = self.repo.git('log', '--follow', '--find-renames=100%', '--diff-filter=AMC',
                                  '-1', '--format=%ct', 'HEAD', '--', str(path.relative_to(self.repo.root)))
            if not stamp:
                return 'Sin fecha de alta en Git'
            date = datetime.fromtimestamp(int(stamp)).astimezone()
            return f'Agregada al catálogo: {date:%d/%m/%Y a las %H:%M}'
        except (ValueError, OSError):
            return 'Fecha de alta no disponible'

    def show_pairs(self, result):
        pairs, dates = result
        self.status.set_text(f'{len(pairs)} pares para revisar. Las bajas solo se aplican al publicar.')
        if not pairs:
            return
        win = Gtk.Window(title='Comparar fotos', transient_for=self.win, modal=True)
        win.set_default_size(950, 600)
        box = column()
        win.set_child(box)
        title = label(box, '')
        panels = row()
        panels.set_homogeneous(True)
        box.append(panels)
        sides = []
        position = 0

        def toggle(side):
            photo = pairs[position][2 + side]
            if photo.path in self.removals:
                self.removals.pop(photo.path)
            else:
                self.removals[photo.path] = Decision('delete', photo, photo, collection=photo.path.parent.name)
            self.controls()
            show(0)

        for side in range(2):
            panel = column()
            panels.append(panel)
            pic = Gtk.Picture(can_shrink=True, vexpand=True)
            panel.append(pic)
            caption = label(panel, '')
            added = label(panel, '')
            added.add_css_class('dim-label')
            button(panel, 'Ampliar', lambda p=pic: self.zoom(p))
            mark = button(panel, 'Marcar para eliminar', lambda s=side: toggle(s))
            sides.append((pic, caption, added, mark))
        nav = row()
        box.append(nav)
        prev = button(nav, '← Anterior', lambda: show(-1))
        following = button(nav, 'Siguiente →', lambda: show(1))
        button(nav, 'Volver al revisor', win.destroy)

        def show(delta):
            nonlocal position
            position += delta
            _, reason, left, right = pairs[position]
            title.set_text(f'Par {position + 1} de {len(pairs)} · {reason}')
            for (pic, caption, added, mark), item in zip(sides, (left, right)):
                path = item.path
                pic.set_filename(str(path))
                caption.set_text(path.name)
                added.set_text(dates[path])
                marked = path in self.removals
                mark.set_label('Deshacer eliminación' if marked else 'Marcar para eliminar')
                mark.set_sensitive(marked or not any(d.target and d.target.path == path for d in self.decisions.values()))
            prev.set_sensitive(position > 0)
            following.set_sensitive(position + 1 < len(pairs))

        show(0)
        win.present()

    def load(self, paths):
        fallback = self.selected_collection()

        def read():
            existing = {p.path for p in self.batch}
            new = []
            collections = {}
            for path in paths:
                if path not in existing:
                    if path.parent in self.repo.folders.values():
                        collections[path] = path.parent.name
                    elif path.is_relative_to(self.repo.root):
                        raise ValueError('Elige fotos de una colección o una carpeta externa al proyecto.')
                    else:
                        collections[path] = collection_of(path, fallback)
                    new.append(Photo.read(path))
                    existing.add(path)
            catalog = {key: catalog_photos(self.repo.folders[key]) for key in dict.fromkeys(collections.values())}
            return catalog, new, collections

        def loaded(result):
            catalog, new, collections = result
            if new:
                self.catalog.update(catalog)
                self.collections.update(collections)
                self.reviews = {k: v for k, v in self.reviews.items() if k in self.decisions}
                self.i = len(self.batch)
                self.batch.extend(new)
                self.start_analysis()
            else:
                self.status.set_text('Las fotos seleccionadas ya están en el lote.')
        self.work(read, loaded)
        self.status.set_text('Preparando el catálogo y las fotos seleccionadas…')

    def retry_analysis(self):
        self.reviews.pop(self.batch[self.i].path, None)
        self.start_analysis()

    def start_analysis(self):
        self.analyzing = True
        self.show_photo()
        batch = self.batch.copy()
        previous = set(self.reviews)

        def received(photo, result):
            if self.stop.is_set():
                return False
            self.reviews[photo.path] = result
            if self.batch[self.i] is photo:
                self.show_photo()
            elif not self.ready(self.batch[self.i]):
                self.go_ready()
            self.controls()
            return False

        def finished(error):
            if self.stop.is_set():
                return False
            self.analyzing = False
            if error:
                for photo in batch:
                    if not self.ready(photo):
                        self.reviews[photo.path] = ([], photo.path.name, f'Revisión manual: {error}', True)
                self.show_photo()
            self.controls()
            return False

        def run():
            try:
                for key, catalog in self.catalog.items():
                    group = [p for p in batch if self.collections[p.path] == key]
                    if key == 'zapatos':
                        results = analyze_batch(group, catalog, self.repo.folders[key], self.stop, previous)
                    else:
                        results = accessory_reviews(group, catalog, key, self.stop, previous)
                    for photo, result in results:
                        GLib.idle_add(received, photo, result)
            except Exception as error:
                GLib.idle_add(finished, str(error))
            else:
                GLib.idle_add(finished, '')
        Thread(target=run).start()

    def move(self, delta):
        self.i += delta
        self.show_photo()

    def show_photo(self):
        photo = self.batch[self.i]
        decision = self.decisions.get(photo.path)
        existing = self.in_catalog(photo)
        collection = self.collections[photo.path]
        field = 'TALLAS' if collection == 'zapatos' else 'GÉNERO (Dama, Caballero, Niños, Unisex o UNICA)'
        self.format.set_text(f'Destino: {COLLECTIONS[collection]} · MODELO_PRECIO BASE_{field}_color-Color.jpg')
        self.trash_buttons[0].set_visible(not existing)
        self.trash_buttons[1].set_visible(False)
        self.pictures[0].set_filename(str(photo.path))
        self.captions[0].set_text(photo.path.name)
        ready = self.ready(photo)
        self.name_entry.set_sensitive(ready)
        for widget in self.buttons.values():
            widget.set_sensitive(ready)
        if not ready:
            self.pictures[1].set_paintable(None)
            self.captions[1].set_text('Análisis en curso. Puedes revisar las fotos que ya estén listas.')
            for widget in (self.zoom_button, self.prev_match, self.next_match, self.retry_ai, self.swap, self.suggest_ai):
                widget.set_visible(False)
            self.note.set_text('')
            self.progress.set_text('')
            with self.name_entry.handler_block(self.name_handler):
                self.name_entry.set_text(self.drafts.get(photo.path, photo.path.name))

            self.status.set_text(f'Foto {self.i + 1} de {len(self.batch)} · Identificando modelo y colores en este equipo…')
            self.controls()
            return
        self.matches, suggestion, note, failed = self.reviews.get(
            photo.path, ([], photo.path.name, 'Edita el nombre del archivo del catálogo.', False))
        self.note.set_text(note)
        self.suggest_ai.set_visible(not existing and collection != 'zapatos')
        self.retry_ai.set_visible(failed)
        self.j = next((j for j, (_, p) in enumerate(self.matches) if decision and p is decision.target), 0)
        with self.name_entry.handler_block(self.name_handler):
            self.name_entry.set_text(self.drafts.get(photo.path, decision.name if decision and decision.name else suggestion))
        self.buttons['add'].set_visible(not existing)
        self.buttons['delete'].set_label('Eliminar del catálogo' if existing else 'Eliminar derecha del catálogo')
        self.buttons['replace'].set_label('Renombrar archivo' if existing else ACTIONS['replace'])
        self.buttons['skip'].set_label('Dejar sin cambios' if existing else ACTIONS['skip'])
        self.match(0)
        saved = decision and decision.action == 'saved'
        if saved:
            self.name_entry.set_sensitive(False)
            self.suggest_ai.set_visible(False)
            self.retry_ai.set_visible(False)
            for widget in self.buttons.values():
                widget.set_sensitive(False)
        hint = 'Ya guardada en el catálogo local.' if saved else 'Elige una acción.'
        self.status.set_text(f'Foto {self.i + 1} de {len(self.batch)} · {len(self.decisions)} revisadas. {hint}')
        self.progress.set_text(description(decision) if decision else 'Sin decisión.')
        self.controls()

    def match(self, delta):
        self.j += delta
        self.target = None
        self.swap.set_visible(False)
        self.trash_buttons[1].set_visible(False)
        if self.matches:
            similarity, other = self.matches[self.j]
            in_catalog = self.in_catalog(other)
            self.swap.set_visible(not in_catalog)
            self.trash_buttons[1].set_visible(not in_catalog)
            if in_catalog and 'variante' not in similarity:
                self.target = other
            origin = 'Catálogo' if in_catalog else 'Otra foto del lote'
            self.captions[1].set_text(f'{self.j + 1}/{len(self.matches)} · {origin} · {similarity}\n{other.path.name}')
            self.pictures[1].set_filename(str(other.path))
        else:
            self.pictures[1].set_paintable(None)
            self.captions[1].set_text(self.note.get_text())
            self.note.set_text('')
        self.zoom_button.set_visible(bool(self.matches))
        self.prev_match.set_visible(len(self.matches) > 1)
        self.next_match.set_visible(len(self.matches) > 1)
        self.prev_match.set_sensitive(self.j > 0)
        self.next_match.set_sensitive(self.j + 1 < len(self.matches))
        for key in ('delete', 'replace'):
            self.buttons[key].set_sensitive(self.target is not None)
        current = self.batch[self.i]
        if self.in_catalog(current):
            self.buttons['replace'].set_sensitive(True)
            self.buttons['delete'].set_sensitive(True)
        elif (decision := self.decisions.get(current.path)) and decision.action == 'saved':
            self.buttons['replace'].set_sensitive(False)
            self.buttons['delete'].set_sensitive(False)

    def edit_name(self, entry):
        photo = self.batch[self.i]
        self.drafts[photo.path] = entry.get_text()
        self.decisions.pop(photo.path, None)
        self.progress.set_text('Nombre editado. Elige una acción para confirmar.')
        self.controls()

    def zoom(self, pic):
        if pic.get_file():
            win = Gtk.Window(title=pic.get_file().get_basename(), transient_for=pic.get_root(), modal=True)
            win.set_default_size(900, 700)
            scroll = Gtk.ScrolledWindow()
            scroll.set_child(Gtk.Picture(file=pic.get_file(), can_shrink=False))
            win.set_child(scroll)
            win.present()

    def decide(self, action):
        photo = self.batch[self.i]
        try:
            collection = self.collections[photo.path]
            name = output_name(photo, self.name_entry.get_text(), collection) if action in ('add', 'replace') else ''
            target = photo if self.in_catalog(photo) else self.target
            decision = Decision(action, photo, target if action in ('replace', 'delete') else None, name, collection)
            tentative = {**self.decisions, photo.path: decision}
            self.repo.plan([*tentative.values(), *self.removals.values()])
            if action == 'add':
                self.repo.save_addition(decision)
                decision.action = 'saved'
        except (ValueError, OSError) as exc:
            self.status.set_text(str(exc))
            self.progress.set_text(f'No se guardó: {exc}')
            return
        self.decisions = tentative
        target_index = self.next_ready()
        self.i = target_index if target_index is not None else next(
            (i for i, p in enumerate(self.batch) if p.path not in tentative), self.i)
        self.show_photo()
        if action == 'add':
            self.status.set_text(f'✓ Guardada en {COLLECTIONS[collection]}: {name}')
            self.progress.set_text('✓ Foto añadida al catálogo local. Para subir los cambios a GitHub, usa «Revisar y publicar…».')

    def summary(self):
        decisions = [*self.decisions.values(), *self.removals.values()]
        try:
            snapshot, changes = self.repo.preview(decisions)
        except (ValueError, OSError) as exc:
            self.status.set_text(str(exc))
            return
        win = Gtk.Window(title='Publicar proyecto completo · develop', transient_for=self.win, modal=True)
        win.set_default_size(800, 480)
        box = column()
        win.set_child(box)
        scroll = Gtk.ScrolledWindow(vexpand=True)
        lines = column()
        label(lines, f'Archivos que se publicarán en todo el proyecto: {len(changes)}')
        kinds = {'A': 'Añadir', 'M': 'Modificar', 'D': 'Eliminar', 'T': 'Cambiar tipo'}
        for kind, path in changes:
            label(lines, f'{kinds.get(kind, kind)}: {path}')
        if decisions:
            label(lines, 'Decisiones del revisor')
        for d in decisions:
            label(lines, f'{COLLECTIONS[d.collection]} · {description(d)}')
        scroll.set_child(lines)
        box.append(scroll)
        if changes:
            entries = []
            for title, initial in [('Mensaje del commit', commit_message(changes)), ('Autor', ''), ('Correo', '')]:
                if not initial:
                    try:
                        initial = self.repo.git('config', '--get', 'user.name' if title == 'Autor' else 'user.email')
                    except ValueError:
                        pass
                label(box, title)
                entry = Gtk.Entry(text=initial)
                box.append(entry)
                entries.append(entry)

            def publish():
                args = [e.get_text() for e in entries]
                win.destroy()
                self.work(lambda: self.repo.publish(decisions, snapshot, *args), self.done)
            button(box, 'Confirmar y subir todo a develop', publish)
        else:
            label(box, 'Sin cambios que publicar.')
            button(box, 'Finalizar lote', lambda: (win.destroy(), self.done(None)))
        button(box, 'Volver a la revisión', win.destroy)
        win.present()

    def done(self, commit):
        self.batch, self.catalog, self.decisions = [], {}, {}
        self.collections = {}
        self.drafts.clear()
        self.removals.clear()
        self.reviews.clear()
        self.i = 0
        self.status.set_text(f'Lote publicado en develop: {commit[:10]}.' if commit else 'Lote finalizado sin cambios.')
        self.controls()


if __name__ == '__main__':
    app = Gtk.Application(application_id='co.avh2.RevisorFotos')
    def activate(application):
        if application.get_active_window():
            application.get_active_window().present()
        else:
            Reviewer(application)
    app.connect('activate', activate)
    sys.exit(app.run(sys.argv))
